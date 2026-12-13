"""A synthetic clock experiment for Larry V2. No network, model, or real messages."""

from dataclasses import asdict, dataclass
import json


@dataclass(frozen=True)
class Event:
    id: str
    author: str
    body: str


@dataclass(frozen=True)
class Receipt:
    review: int
    event: str
    body: str
    state: str


@dataclass(frozen=True)
class Checkpoint:
    review: int
    due: int
    seen: tuple[Event, ...]
    grants: tuple[str, ...]

    def save(self) -> str:
        return json.dumps(asdict(self))

    @classmethod
    def load(cls, saved: str):
        row = json.loads(saved)
        return cls(row["review"], row["due"], tuple(Event(**e) for e in row["seen"]),
                   tuple(row["grants"]))


@dataclass(frozen=True)
class View:
    history: tuple[Event, ...]
    receipts: tuple[Receipt, ...]
    grants: tuple[str, ...]


def poll(saved: Checkpoint, view: View, now: int, *, reminder: int | None = None) -> str:
    """Decide whether a review is due. No action is selected or executed here."""
    if now >= saved.due:
        return "deadline"
    if reminder is not None and now >= reminder:
        return "reminder"
    if view.grants != saved.grants:
        return "permissions changed"

    # This sample uses an append-only history and one final receipt per event.
    # If we cannot verify the prefix or identity, ask for a fresh review.
    if view.history[:len(saved.seen)] != saved.seen:
        return "history changed"
    if len({event.id for event in view.history}) != len(view.history):
        return "ambiguous identity"
    for event in view.history[len(saved.seen):]:
        if event.author != "Larry":
            return "new input"
        matches = [r for r in view.receipts if r.event == event.id]
        if len(matches) != 1:
            return "unverified event"
        receipt = matches[0]
        if (receipt.review != saved.review or receipt.state != "accepted"
                or receipt.body != event.body):
            return "unverified event"
    return "wait"


def scene():
    original = Event("e1", "Player", "I like the harbor at dusk.")
    posted = Event("e2", "Larry", "The paper lanterns are lit.")
    saved = Checkpoint(7, 600, (original,), ("observe", "speak"))
    receipt = Receipt(saved.review, posted.id, posted.body, "accepted")
    return saved, View((original, posted), (receipt,), saved.grants)


def main():
    saved, view = scene()
    print("Synthetic clock | no model calls | no messages sent")
    print("Only change since review 7: Larry's confirmed line")
    print("seconds   any change    receipt-aware")
    for now in (2, 599, 600):
        if now == 599:
            saved = Checkpoint.load(saved.save())
        naive = "review" if now >= saved.due or view.history != saved.seen else "wait"
        print(f"{now:>7}   {naive:<13} {poll(saved, view, now)}")
    print(f"At deadline: {len(view.history)} lines, {len(view.receipts)} receipt")
    print(f'  Larry: "{view.history[-1].body}"')
    arriving = Event("e3", "Player", "Which pier?")
    other = View(view.history + (arriving,), view.receipts, view.grants)
    print("Separate branches from the same checkpoint at 2 seconds")
    print("  Player replies ->", poll(saved, other, 2))
    print("  Reminder due   ->", poll(saved, view, 2, reminder=2))


if __name__ == "__main__":
    main()
