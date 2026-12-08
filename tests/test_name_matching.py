"""Products, tenures and segments are recognised whatever the spacing, hyphens, case, plural or one-letter typo; an unrelated passage is never quoted. Offline."""
import pytest

from app import names
from app.chat import Chat
from app.config import get_settings
from app.llm import FakeLLM
from app.log import log
from app.rag import expand_query, named_dims, named_products
from tests.test_chat_fixes import FakeEmbeddings
from tests.test_gate2 import call, store, verified  # noqa: F401  (shared fixtures)
from tests.test_rate_and_upload_fixes import rate_row, rates  # noqa: F401  (a store with fixed deposit and 20-year home loan rows)


# ---------------------------------------------------------------- 1. recognition

@pytest.mark.parametrize("text", ["homeloan rate", "home-loan rate", "Home Loan rate", "HOME LOANS rate", "home loans", "home_loan", "Home  -  Loan interest", "housing loan rate", "mortgage rate",
                                  "homelaon rate", "hom loan rate", "home-loanss rate"])
def test_a_home_loan_is_recognised_in_any_spelling(text):
    assert named_products(text) == ["home_loan"]


@pytest.mark.parametrize("text", ["fixeddeposit rate", "fixed-deposit rate", "Fixed Deposits rate", "FIXED DEPOSIT", "fd rate", "FDs", "fd-rate", "term deposit rate", "fixd deposit rate", "fixed depsoit"])
def test_a_fixed_deposit_is_recognised_in_any_spelling(text):
    assert named_products(text) == ["fixed_deposit"]


@pytest.mark.parametrize("text,product", [("personalloan rate", "personal_loan"), ("car-loans rate", "car_loan"), ("recurring deposits", "recurring_deposit"), ("rd rate", "recurring_deposit"), ("savings account interest", "savings_account")])
def test_other_products_follow_the_same_rules(text, product):
    assert named_products(text) == [product]


@pytest.mark.parametrize("text", ["what is the standard rate", "my balance", "bird flu", "fdx", "the rdp", "how are you", "interest", "a loan please", "homes and loans"])
def test_ordinary_words_and_short_names_with_a_typo_are_not_mistaken_for_a_product(text):
    assert named_products(text) == []


@pytest.mark.parametrize("text,months", [
    ("15 year", 180), ("15 years", 180), ("15-year", 180), ("15 - year", 180), ("15yr", 180), ("15 yr", 180), ("15yrs", 180), ("15 YRS", 180), ("a 15 Year loan", 180),
    ("180 months", 180), ("180 month", 180), ("180months", 180), ("180 mos", 180), ("12 months", 12), ("12-month", 12), ("12mo", 12), ("1 year", 12), ("20 yrs", 240),
    ("15 yeras", 180), ("15 yaer", 180), ("12 monhts", 12), ("12 mnoths", 12),
])
def test_a_tenure_is_read_in_any_form(text, months):
    assert named_dims(f"what is the home loan rate for {text}")["tenure_months"] == months


@pytest.mark.parametrize("text", ["what is the rate", "a 5 lakh loan", "rate on 10% of 3 lakh", "room 15 b", "item 12 x"])
def test_no_tenure_is_invented(text):
    assert "tenure_months" not in named_dims(text)


@pytest.mark.parametrize("text,segment", [("senior citizen", "senior_citizen"), ("senior citizens", "senior_citizen"), ("senior-citizen", "senior_citizen"), ("seniorcitizen", "senior_citizen"), ("Senior Citizens", "senior_citizen"),
                                          ("seniro citizen", "senior_citizen"), ("for a senior", "senior_citizen"), ("staff", "staff"), ("NRI", "nri"), ("non-resident", "nri"), ("general", "general"), ("pensioner", "senior_citizen")])
def test_a_segment_is_read_in_any_form(text, segment):
    assert named_dims(f"fd rate for {text}")["segment"] == segment


@pytest.mark.parametrize("a,b,expected", [("homeloan", "homeloan", True), ("homeloan", "homelaon", True), ("homeloan", "homelan", True), ("homeloan", "homeloann", True), ("homeloan", "homxloan", True),
                                          ("homeloan", "homlaon", False), ("fd", "fx", True), ("abc", "abcde", False)])
def test_within_one_allows_one_added_dropped_changed_or_swapped_letter(a, b, expected):
    assert names.within_one(a, b) is expected


def test_short_names_must_match_exactly_but_long_ones_may_have_a_typo():
    assert names.same_name("fds", "fd") and not names.same_name("fx", "fd") and names.same_name("homelaon", "homeloan") and not names.same_name("homes", "homeloan")


def test_a_query_that_names_a_product_in_another_spelling_also_searches_for_its_label():
    assert "Home loan" in expand_query("interest on a homeloan") and "Fixed deposit" in expand_query("fixeddeposit rate")
    assert expand_query("home loan rate").lower().count("home loan") == 1            # already spelled out: nothing is added


# ---------------------------------------------------------------- the NA-05 path in any spelling

UNLISTED = "Home loan rates are listed for 20 years, not for 15 years."


@pytest.mark.parametrize("text", [
    "what is the interest rate on a 15 year homeloan",
    "what is the interest rate on a 15 year home loan",
    "home-loan rate for 15-year",
    "Home Loans interest 15 yr",
    "HOMELOAN RATE 15YRS",
    "home loan rate for 180 months",
    "hom loan rate 15 years",
    "homelaon interest rate for a 15 yeras",
])
def test_a_tenure_the_table_does_not_list_is_answered_by_code_with_the_handoff_button_in_every_spelling(rates, text):
    llm = FakeLLM(["the model must not be asked"])
    with log.request("chat") as state:
        result = Chat(rates, llm=llm).turn(text)
    assert result["reply"] == UNLISTED and not llm.calls and "8.50" not in result["reply"] and result["citations"] == []
    assert result["actions"] == [{"id": "handoff", "label": get_settings().contact["handoff_button"]}] and result["tools_called"] == ["lookup_rate"]
    assert "rate_not_listed" in state["obs"]["reason_codes"] and state["obs"]["outcome"] == "declined" and state["obs"]["route"] == "code_only"


def test_the_unlisted_segment_and_the_unlisted_fixed_deposit_tenure_are_answered_the_same_way(rates):
    deposit = Chat(rates, llm=FakeLLM(["no"])).turn("fixeddeposit rate for 36 months")
    assert deposit["reply"] == "Fixed deposit rates are listed for 12 months and 24 months, not for 3 years." and deposit["actions"]
    staff = Chat(rates, llm=FakeLLM(["no"])).turn("staff fd rate for 12 months")
    assert staff["reply"] == "Fixed deposit rates for 12 months are listed for the general and senior citizen segment, not for the staff segment." and staff["actions"]


@pytest.mark.parametrize("text", ["interest on a 20 year homeloan", "what is the home loan rate", "emi for a 15 year homeloan", "what is the rate", "fd rate for 15 years and home loan rate for 15 years"])
def test_listed_unnamed_emi_and_ambiguous_questions_still_go_to_the_agent(rates, text):
    llm = FakeLLM(["Noted."])
    result = Chat(rates, llm=llm).turn(text)
    assert len(llm.calls) == 1 and result["reply"] != UNLISTED


@pytest.mark.parametrize("text", ["senior citizen fd rate for 12 months", "SeniorCitizen FD rate 12 months", "fixed-deposits rate for senior-citizens, 12-month", "fd rate 12 mo senior citizens"])
def test_the_twelve_month_senior_citizen_deposit_keeps_working_in_any_spelling(rates, text):
    llm = FakeLLM([call("lookup_rate", product="fixed_deposit", tenure_months=12, segment="general"), "The rate is 7.60%."])
    result = Chat(rates, llm=llm).turn(text)
    assert "7.60%" in result["reply"] and "7.10" not in result["reply"] and "12 months" in result["reply"] and "senior citizen segment" in result["reply"] and result["actions"] == []


# ---------------------------------------------------------------- 2. only related passages are quoted when a reply fails verification

def passage(number, text, product="home_loan"):
    return {"chunk_id": f"c{number}", "section_id": f"s{number}", "doc_id": f"d{number}", "text": text, "page": number, "version": "1", "effective_date": "2026-10-01", "confidence": 1.0, "namespace": "bank",
            "owner_key": "bank", "lifecycle": "active", "product": product, "doc_type": "policy"}


ELIGIBILITY = passage(1, "Home loan eligibility: applicants need two years of employment and a minimum monthly income. Documents are checked at the branch.")
OFFERS = passage(2, "Fictional offer: new salary accounts receive a debit card issuance fee waiver until 31 December 2026.", product="debit_card")
CHEQUE = passage(3, "Cheque books come in 20, 40 or 60 leaves. Delivery takes five working days.", product="cheque_book")


def library(store, *rows):
    for row in rows:
        store.put("chunks", {"chunk_id": row["chunk_id"]}, row)
    return store


def ask_with_a_bad_citation(store, question, query):
    llm = FakeLLM([call("search_bank_knowledge", query=query), "The answer is in the documents [9]."])
    return Chat(store, llm=llm, embeddings=FakeEmbeddings()).turn(question)


def test_a_failed_citation_never_quotes_passages_that_lack_the_questions_words(store):
    result = ask_with_a_bad_citation(library(store, ELIGIBILITY), "what is the interest rate on a 15 year homeloan", "home loan interest rate")
    cfg = get_settings()
    assert result["reply"] == cfg.messages["answers"]["not_found"] and "eligibility" not in result["reply"].lower() and "Source:" not in result["reply"]
    assert result["actions"] == [{"id": "handoff", "label": cfg.contact["handoff_button"]}] and result["citations"] == []


def test_the_offers_passages_are_still_quoted_when_their_words_match(store):
    result = ask_with_a_bad_citation(library(store, OFFERS), "what offers are available right now", "offers")
    cfg = get_settings()
    assert result["reply"].startswith(cfg.messages["answers"]["show_sources"]["citation_bank"]) and "fee waiver" in result["reply"] and result["actions"]


def test_only_the_related_passage_is_quoted_when_one_of_two_is_related(store):
    result = ask_with_a_bad_citation(library(store, ELIGIBILITY, CHEQUE), "how long does cheque book delivery take", "cheque book delivery")
    assert "Delivery takes five working days" in result["reply"] and "eligibility" not in result["reply"].lower()


def test_a_number_in_the_question_must_be_in_the_quoted_passage(store):
    result = ask_with_a_bad_citation(library(store, passage(4, "Home loan interest rate: 8.50 percent for 20 years, general customers.")), "what is the interest rate on a 15 year homeloan", "home loan interest rate")
    assert result["reply"] == get_settings().messages["answers"]["not_found"]


def test_a_valid_citation_is_untouched_by_the_filter(store):
    llm = FakeLLM([call("search_bank_knowledge", query="cheque book delivery"), "Delivery takes five working days [1]."])
    result = Chat(library(store, CHEQUE), llm=llm, embeddings=FakeEmbeddings()).turn("how long does cheque book delivery take")
    assert result["reply"] == "Delivery takes five working days [1]." and result["actions"] == []


@pytest.mark.parametrize("question,passage_text,minimum,expected", [
    ("what is the interest rate on a 15 year homeloan", "Home loan eligibility: two years of employment.", 0.5, False),
    ("what is the interest rate on a 15 year homeloan", "Home loan interest rate for a 15 year tenure is listed.", 0.5, True),
    ("what is the interest rate on a 15 year homeloan", "Home loan interest rate for 20 years.", 0.5, False),
    ("what offers are available right now", "Fictional offer: fee waiver.", 0.5, True),
    ("what offers are available right now", "Savings accounts earn interest.", 0.5, False),
    ("what is the", "anything at all", 0.5, True),
])
def test_term_share_counts_distinctive_words_numbers_and_joined_words(question, passage_text, minimum, expected):
    cfg = get_settings()
    ignored = {*cfg.knowledge["retrieval"]["stopwords"], *cfg.verify["show_sources_generic_words"]}
    terms = names.question_terms(question, ignored)
    assert (names.term_share(terms, passage_text) >= minimum) is expected


def test_the_distinctive_words_leave_out_stop_words_and_generic_words():
    cfg = get_settings()
    ignored = {*cfg.knowledge["retrieval"]["stopwords"], *cfg.verify["show_sources_generic_words"]}
    assert names.question_terms("what is the interest rate on a 15 year homeloans", ignored) == ["interest", "rate", "15", "year", "homeloan"]
    assert names.question_terms("what offers are available right now", ignored) == ["offer"]
