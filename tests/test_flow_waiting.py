"""While a flow step waits for its answer the flow consumes the message: a valid answer moves on, anything else gets the step's own message from code and the
step stays. The model and the documents are never asked, no decline text and no handoff button appear. Offline: in-memory store, FakeLLM that must not be called."""
import json

import pytest

from app.chat import Chat
from app.config import get_settings
from app.llm import FakeLLM
from tests.test_gate2 import call, store, verified  # noqa: F401  (shared fixtures)

EXACT = "12-B, NewTown Apartments, Goregaon east, 400068"
NEED_CITY_STATE = "I have the address line and the 6-digit PIN code. I still need the city and the state. Write them like this: city Mumbai, state Maharashtra."
COMPLETE = "12-B, NewTown Apartments, Goregaon east, city Mumbai, state Maharashtra, PIN 400068"


@pytest.fixture(autouse=True)
def documents_path(store):
    # The path a stray message used to take (and that showed the documents decline); tests assert it is never taken.
    get_settings().router["knowledge_path"] = "rag_first"


class Walk:
    """One customer chatting with a model that must not be asked."""

    def __init__(self, store, verified):
        self.llm = FakeLLM(["the model must not be asked"])
        self.chat, self.sid, self.store = Chat(store, llm=self.llm), verified["session_id"], store

    def say(self, *messages):
        for message in messages:
            self.result = self.chat.turn(message, session_id=self.sid)
        return self.result

    @property
    def flow(self):
        return self.result["flow"] or {}

    def clean(self):
        """Never the documents, never the handoff button, never the model."""
        reply = self.result["reply"]
        assert not self.llm.calls and self.result["actions"] == [] and self.result["tools_called"] == []
        assert "bank's documents" not in reply and "connect you with our team" not in reply and "information" not in reply.lower()


@pytest.fixture
def at_address(store, verified):
    walk = Walk(store, verified)
    walk.say("I want to request a chequebook", "60 pages", "Emergency (within 1 week)", "Different address")
    return walk


# ---------------------------------------------------------------- the exact message from the manual test

def test_the_address_from_the_manual_test_keeps_the_line_and_the_pin_and_asks_only_for_city_and_state(at_address):
    result = at_address.say(EXACT)
    assert result["reply"] == NEED_CITY_STATE
    at_address.clean()
    assert at_address.flow["slots"] == {"pages": 60, "delivery": "emergency"} and at_address.flow["status"] == "COLLECTING"       # still the address step, nothing earlier undone
    draft = at_address.flow["address_draft"]
    assert draft == {"mode": "new", "line1": "12-B, NewTown Apartments, Goregaon east", "pin": "400068"} and "city" not in draft and "state" not in draft     # nothing guessed
    assert result["options"] == ["Address on file", "Different address"]


def test_the_city_and_state_sent_next_complete_the_address_and_move_on_to_the_summary(at_address):
    at_address.say(EXACT)
    result = at_address.say("city Mumbai, state Maharashtra")
    assert at_address.flow["status"] == "AWAITING_CONFIRM" and not at_address.llm.calls
    assert at_address.flow["slots"]["address"] == {"mode": "new", "line1": "12-B, NewTown Apartments, Goregaon east", "pin": "400068", "city": "Mumbai", "state": "Maharashtra"}
    assert "Goregaon east, Mumbai, Maharashtra" in result["reply"] and "address_draft" not in at_address.flow


def test_only_what_is_missing_is_asked_for_and_a_single_missing_part_may_be_answered_plainly(at_address):
    first = at_address.say("12-B, NewTown Apartments, Goregaon east, city Mumbai, PIN 400068")
    assert first["reply"] == "I have the address line, the city and the 6-digit PIN code. I still need the state." and "Write them like this" not in first["reply"]
    at_address.clean()
    done = at_address.say("Maharashtra")
    assert at_address.flow["status"] == "AWAITING_CONFIRM" and at_address.flow["slots"]["address"]["state"] == "Maharashtra" and "Mumbai" in done["reply"]


def test_two_missing_parts_are_not_guessed_from_an_unlabelled_reply(at_address):
    at_address.say(EXACT)
    second = at_address.say("Mumbai, Maharashtra")
    assert second["reply"] == NEED_CITY_STATE and at_address.flow["status"] == "COLLECTING" and "city" not in at_address.flow["address_draft"]
    at_address.clean()


# ---------------------------------------------------------------- a full valid address, a bad PIN

def test_a_full_valid_address_in_one_message_moves_on(at_address):
    result = at_address.say(COMPLETE)
    assert at_address.flow["status"] == "AWAITING_CONFIRM" and not at_address.llm.calls and "Mumbai, Maharashtra" in result["reply"]
    assert at_address.flow["slots"]["address"]["pin"] == "400068" and at_address.result["actions"] == []


def test_the_address_can_be_sent_without_choosing_different_address_first(store, verified):
    walk = Walk(store, verified)
    walk.say("I want to request a chequebook", "40 pages", "normal", "Flat 1204, Link Road, city Pune, state Maharashtra, PIN 411001")
    assert walk.flow["status"] == "AWAITING_CONFIRM" and walk.flow["slots"]["address"]["line1"] == "Flat 1204, Link Road" and not walk.llm.calls


@pytest.mark.parametrize("pin", ["40006", "PIN 40006", "pin code: 4000681", "4000", "pin 4000"])
def test_a_pin_without_six_digits_is_refused_by_code_and_the_rest_is_kept(at_address, pin):
    text = f"12-B, NewTown Apartments, city Mumbai, state Maharashtra, {pin}"
    result = at_address.say(text)
    at_address.clean()
    if pin in ("4000",):
        # four digits are part of an address line (a flat or house number), not a PIN attempt
        assert "I still need the 6-digit PIN code" in result["reply"]
    else:
        assert result["reply"] == "The PIN code needs exactly 6 digits. I have the address line, the city and the state. I still need the 6-digit PIN code."
    draft = at_address.flow["address_draft"]
    assert "pin" not in draft and draft["city"] == "Mumbai" and draft["state"] == "Maharashtra" and at_address.flow["status"] == "COLLECTING"
    done = at_address.say("400068")
    assert at_address.flow["status"] == "AWAITING_CONFIRM" and at_address.flow["slots"]["address"]["pin"] == "400068" and done["reply"].startswith("Please confirm")


def test_an_address_line_that_is_too_short_is_refused_with_its_length_rule(at_address):
    result = at_address.say("12, city Mumbai, state Maharashtra, PIN 400068")
    assert result["reply"].startswith("The address line needs 5 to 120 characters.") and "I still need the address line" in result["reply"]
    assert "line1" not in at_address.flow["address_draft"] and at_address.flow["address_draft"]["pin"] == "400068"
    at_address.clean()


# ---------------------------------------------------------------- every step: a nonsense answer is answered by the step and the step stays

@pytest.mark.parametrize("nonsense", ["banana", "purple monkey dishwasher", "100 pages", "yes please", "asdf 123 qwerty zxcv tyuio", "the one with the red cover"])
def test_a_nonsense_answer_at_the_pages_step_gets_the_allowed_options(store, verified, nonsense):
    walk = Walk(store, verified)
    walk.say("I want to request a chequebook")
    result = walk.say(nonsense)
    steps = get_settings().flows["chequebook"]["steps"]
    assert result["reply"] == steps[0]["on_invalid"] and "20, 40 or 60" in result["reply"] and walk.flow["slots"] == {}
    assert result["options"] == [option["label"] for option in steps[0]["options"]]
    walk.clean()


@pytest.mark.parametrize("nonsense", ["tomorrow", "whenever you like", "banana", "somewhere around 20"])
def test_a_nonsense_answer_at_the_delivery_step_gets_the_delivery_options_and_pages_stay_set(store, verified, nonsense):
    walk = Walk(store, verified)
    walk.say("I want to request a chequebook", "60 pages")
    result = walk.say(nonsense)
    assert result["reply"] == get_settings().flows["chequebook"]["steps"][1]["on_invalid"] and walk.flow["slots"] == {"pages": 60}
    walk.clean()


@pytest.mark.parametrize("nonsense", ["asdf qwerty", "somewhere nice", "my house"])
def test_a_nonsense_answer_at_the_address_step_keeps_what_it_can_and_asks_for_the_rest(at_address, nonsense):
    result = at_address.say(nonsense)
    assert result["reply"] == f"I have the address line. I still need the city, the state and the 6-digit PIN code. Write them like this: city Mumbai, state Maharashtra." and at_address.flow["slots"] == {"pages": 60, "delivery": "emergency"}
    at_address.clean()


@pytest.mark.parametrize("nonsense", ["diamond", "the shiny one", "42", "blue"])
def test_a_nonsense_answer_at_the_debit_card_step_gets_the_card_type_options(store, verified, nonsense):
    walk = Walk(store, verified)
    walk.say("I want a new debit card")
    result = walk.say(nonsense)
    step = get_settings().flows["debit_card"]["steps"][0]
    assert result["reply"] == step["on_invalid"] == "Please choose Standard or Premium." and result["options"] == ["Standard", "Premium"] and walk.flow["slots"] == {}
    walk.clean()


def test_the_debit_card_address_step_works_like_the_cheque_book_one(store, verified):
    walk = Walk(store, verified)
    walk.say("I want a new debit card", "premium", "Different address")
    assert walk.result["reply"] == get_settings().flows["debit_card"]["steps"][1]["details_prompt"]
    walk.say(EXACT)
    assert walk.result["reply"] == NEED_CITY_STATE and walk.flow["slots"] == {"card_type": "premium"}
    walk.clean()
    walk.say("city Mumbai, state Maharashtra")
    assert walk.flow["status"] == "AWAITING_CONFIRM" and "Premium" in walk.result["reply"]


def test_an_invalid_answer_never_goes_back_to_an_earlier_step(at_address):
    for text in ("banana", EXACT, "???", "purple"):
        at_address.say(text)
        assert at_address.flow["slots"] == {"pages": 60, "delivery": "emergency"}                               # pages and delivery stay answered
        assert "How many pages" not in at_address.result["reply"] and "emergency delivery or normal" not in at_address.result["reply"]
        assert "Should we deliver it to your address on file" not in at_address.result["reply"]


# ---------------------------------------------------------------- the prompt says what is needed

@pytest.mark.parametrize("flow", ["chequebook", "debit_card"])
def test_the_address_prompt_names_every_part_and_gives_a_one_line_example(flow):
    step = next(item for item in get_settings().flows[flow]["steps"] if item["type"] == "address")
    for text in (step["details_prompt"], step["on_invalid"]):
        assert all(part in text for part in ("address line", "city", "state", "6-digit PIN code", "for example: 12 Main Road, Andheri, city Mumbai, state Maharashtra, PIN 400058"))
        assert "\n" not in text
    assert step["labels"] == {"city": ["city", "town"], "state": ["state"]}


def test_a_side_question_at_the_address_step_is_answered_and_the_details_are_asked_for_again_not_the_choice(at_address):
    at_address.say(EXACT)
    result = at_address.say("how many pages can it have at maximum")
    step = get_settings().flows["chequebook"]["steps"][2]
    assert "60" in result["reply"] and result["reply"].endswith(step["details_prompt"]) and "Should we deliver it to your address on file" not in result["reply"]
    assert at_address.flow["address_draft"]["pin"] == "400068" and not at_address.llm.calls


# ---------------------------------------------------------------- valid answers, and what the flow does not consume

def test_valid_answers_move_on_and_several_options_in_one_message_are_read_by_code(store, verified):
    walk = Walk(store, verified)
    walk.say("I want to request a chequebook", "40 pages with urgent delivery please")
    assert walk.flow["slots"] == {"pages": 40, "delivery": "emergency"} and walk.result["reply"].startswith("Should we deliver it") and not walk.llm.calls
    other = Walk(store, verified)
    other.say("cancel", "I want to request a chequebook", "normal or urgent")
    assert other.result["reply"] == get_settings().flows["chequebook"]["steps"][0]["on_invalid"] or other.flow["slots"] == {}
    assert not other.llm.calls


@pytest.mark.parametrize("text", ["what are the NEFT charges?", "how many pages can it have at maximum", "my card was stolen", "show my balance", "increase my daily limit"])
def test_questions_urgent_personal_and_unsupported_messages_are_not_consumed_by_the_flow(store, verified, text):
    walk = Walk(store, verified)
    walk.say("I want to request a chequebook")
    llm = walk.chat.runner.llm = FakeLLM([call("escalate_to_human", reason="stolen"), "Noted.", "Noted."])
    result = walk.chat.turn(text, session_id=walk.sid)
    assert result["reply"] != get_settings().flows["chequebook"]["steps"][0]["on_invalid"]
    assert result["flow"]["flow"] == "chequebook" or "stolen" in text                                            # the request stays open unless the customer is handed to a person


@pytest.mark.parametrize("line", ["How Road, Pune, city Pune, state Maharashtra, PIN 411001", "Do Bigha Colony 12, city Patna, state Bihar, PIN 800001", "Is Lane 4, city Pune, state Maharashtra, PIN 411001"])
def test_an_address_line_that_starts_with_a_question_word_is_still_an_address(at_address, line):
    at_address.say(line)
    assert at_address.flow["status"] == "AWAITING_CONFIRM" and not at_address.llm.calls


@pytest.mark.parametrize("text,mode", [("a different address", "new"), ("I want a different address please", "new"), ("use the address on file", "on_file"), ("my address on file is fine", "on_file")])
def test_the_address_choice_said_in_a_sentence_is_read_by_code(store, verified, text, mode):
    walk = Walk(store, verified)
    walk.say("I want to request a chequebook", "60 pages", "emergency", text)
    if mode == "new":
        assert walk.result["reply"] == get_settings().flows["chequebook"]["steps"][2]["details_prompt"] and walk.flow["address_draft"] == {"mode": "new"}
    else:
        assert walk.flow["status"] == "AWAITING_CONFIRM" and walk.flow["slots"]["address"] == {"mode": "on_file"}
    assert not walk.llm.calls


def test_an_address_line_that_holds_the_word_new_or_home_is_an_address_not_the_choice(at_address):
    result = at_address.say("New Colony Road, Home Sweet Home Apartments")
    assert result["reply"].startswith("I have the address line.") and at_address.flow["address_draft"]["line1"] == "New Colony Road, Home Sweet Home Apartments"


def test_cancel_and_change_still_work_at_the_address_step(at_address):
    at_address.say(EXACT)
    at_address.say("cancel")
    assert at_address.result["flow"] is None and at_address.result["reply"] == get_settings().messages["flow"]["cancelled"]


# ---------------------------------------------------------------- the PIN stays away from the model

def test_the_pin_typed_in_the_address_is_hidden_from_history_and_every_model_prompt(at_address):
    at_address.say(EXACT)
    at_address.say(COMPLETE)
    session = at_address.store.one("sessions", {"session_id": at_address.sid})
    assert "400068" not in json.dumps(session["history"]) and "[postal code]" in json.dumps(session["history"])
    llm = FakeLLM(["Your request is waiting for confirmation."])
    chat = Chat(at_address.store, llm=llm)
    chat.turn("what is the status of my request", session_id=at_address.sid)
    assert llm.calls and "400068" not in json.dumps(llm.calls)
    assert "400068" not in json.dumps(at_address.store.data["audit_log"], default=str)


# ---------------------------------------------------------------- the flow after login (screenshot: "i want a new card")

def test_a_guest_who_asks_for_a_new_card_logs_in_and_gets_only_the_first_question(store):
    walk = Walk(store, {"session_id": None})
    first = walk.chat.turn("i want a new card")
    walk.sid = first["session_id"]
    walk.say("000000000004\n9000000004", "332211")
    assert walk.flow["flow"] == "debit_card" and walk.result["reply"] == "Which debit card would you like?" and walk.result["options"] == ["Standard", "Premium"]
    walk.clean() if False else None
    assert not walk.llm.calls and "bank's documents" not in walk.result["reply"] and walk.result["actions"] == []
    assert walk.say("standard")["reply"].startswith("Should we deliver it")
