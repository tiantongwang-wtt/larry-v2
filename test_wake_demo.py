"""Regression tests for the public clock experiment, using a virtual timeline."""

from dataclasses import replace
import unittest

from wake_demo import Checkpoint, Event, Receipt, poll, scene


class WakeTests(unittest.TestCase):
    def setUp(self):
        self.saved, self.view = scene()

    def test_own_line_changes_history_without_forcing_a_review(self):
        self.assertNotEqual(self.saved.seen, self.view.history)
        self.assertEqual(poll(self.saved, self.view, 2), "wait")
        self.assertEqual(self.view, scene()[1])

    def test_restart_one_second_before_deadline(self):
        restored = Checkpoint.load(self.saved.save())
        self.assertEqual(poll(restored, self.view, 599), "wait")
        self.assertEqual(poll(restored, self.view, 600), "deadline")
        self.assertEqual(poll(restored, self.view, 601), "deadline")
        self.assertEqual(self.view.history[-1].body, self.view.receipts[0].body)

    def test_player_can_quote_the_same_words(self):
        quote = Event("e3", "Player", self.view.history[-1].body)
        view = replace(self.view, history=self.view.history + (quote,))
        self.assertEqual(poll(self.saved, view, 2), "new input")

    def test_reminder_has_its_own_deadline(self):
        self.assertEqual(poll(self.saved, self.view, 1, reminder=2), "wait")
        self.assertEqual(poll(self.saved, self.view, 2, reminder=2), "reminder")

    def test_permission_change_is_visible(self):
        view = replace(self.view, grants=("observe",))
        self.assertEqual(poll(self.saved, view, 2), "permissions changed")

    def test_unproven_effect_cannot_suppress_a_review(self):
        receipt, = self.view.receipts
        cases = [(), (receipt, receipt), (replace(receipt, state="unknown"),),
                 (replace(receipt, review=6),), (replace(receipt, event="different"),),
                 (replace(receipt, body="different"),)]
        for receipts in cases:
            with self.subTest(receipts=receipts):
                view = replace(self.view, receipts=receipts)
                self.assertEqual(poll(self.saved, view, 2), "unverified event")

    def test_history_edits_are_visible(self):
        first, last = self.view.history
        view = replace(self.view, history=(replace(first, body="Correction"), last))
        self.assertEqual(poll(self.saved, view, 2), "history changed")

    def test_duplicate_identity_is_ambiguous(self):
        view = replace(self.view, history=self.view.history + (self.view.history[-1],))
        self.assertEqual(poll(self.saved, view, 2), "ambiguous identity")

    def test_each_line_has_its_own_confirmation(self):
        line = Event("e3", "Larry", "I can see the ferry.")
        extra = Receipt(self.saved.review, line.id, line.body, "accepted")
        view = replace(self.view, history=self.view.history + (line,))
        self.assertEqual(poll(self.saved, view, 2), "unverified event")
        view = replace(view, receipts=view.receipts + (extra,))
        self.assertEqual(poll(self.saved, view, 2), "wait")


if __name__ == "__main__":
    unittest.main()
