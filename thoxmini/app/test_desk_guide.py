"""Offline tests for privacy-sensitive UI transitions without a real screen."""

import json
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import desk_guide as ui


class GuiTests(unittest.TestCase):
    def test_crop_maps_inward_in_any_direction(self):
        frame = {"width": 1024, "height": 640}
        self.assertEqual(ui.rectangle(1, 1, 599, 374, 600, 375, frame), (2, 2, 1020, 636))
        self.assertEqual(ui.rectangle(599, 374, 1, 1, 600, 375, frame), (2, 2, 1020, 636))
        self.assertEqual(ui.rectangle(-90, 0, 800, 500, 600, 375, frame), (0, 0, 1024, 640))

    def test_crop_refuses_click_or_empty_area(self):
        for coords in [(10, 10, 11, 11), (0, 0, 64, 0), (610, 300, 630, 350)]:
            with self.assertRaises(ui.FrameError):
                ui.rectangle(*coords, 600, 375, {"width": 1024, "height": 640})

    def test_invalid_frame_never_returns_a_payload(self):
        with patch.object(ui.subprocess, "run") as run:
            for result in (b"\x00", b"{}", json.dumps({"image": "wrong"})):
                run.return_value = SimpleNamespace(stdout=result, returncode=0)
                with self.assertRaises(ui.FrameError):
                    ui.helper("capture")
            run.return_value = SimpleNamespace(stdout=b"sensitive", returncode=1)
            with self.assertRaises(ui.FrameError) as exc:
                ui.helper("capture")
            self.assertNotIn("sensitive", str(exc.exception))

    def test_incomplete_selection_or_missing_consent_never_sends(self):
        obj = MagicMock()
        obj.busy = False
        obj.frame = {"image": "fixture", "preview": "png", "width": 200, "height": 100}
        obj.blocked = False
        obj.snapshot.return_value = (1, obj.pair, "Where is Save?", "fixture", "png", 200, 100, 5)
        obj.pair = SimpleNamespace(host="127.0.0.1", model="example")
        obj.question.get.return_value = "Where is Save?"
        with patch.object(ui, "confirm", return_value=False) as dialog:
            obj.start_xy = (50, 20)
            obj.selection = None
            ui.Guide.send(obj)
            obj.start_xy = None
            obj.selection = (0, 0, 80, 20)
            ui.Guide.send(obj)
            dialog.assert_not_called()
            obj.selection = None
            ui.Guide.send(obj)
            dialog.assert_called_once()
            self.assertEqual(dialog.call_args.args[4], "Send once")
            obj.run.assert_not_called()

    def test_changing_review_is_never_authorized(self):
        obj = MagicMock()
        obj.busy = obj.blocked = False
        obj.start_xy = obj.selection = None
        original = (1, obj.pair, "Question", "image", "png", 200, 100, 5)
        for index in range(len(original)):
            changed = list(original)
            changed[index] = "changed"
            obj.snapshot.side_effect = (original, tuple(changed))
            with patch.object(ui, "confirm", return_value=True):
                ui.Guide.send(obj)
            obj.run.assert_not_called()

    def test_unsafe_or_oversize_text_stays_local(self):
        for question in ("a\tb", "\u202e", "é" * 257, "  "):
            self.assertFalse(ui.valid_question(question))
        self.assertTrue(ui.valid_question("é" * 256))

    def test_expired_confirmation_never_transmits(self):
        obj = MagicMock()
        obj.busy = obj.blocked = False
        obj.start_xy = obj.selection = None
        obj.snapshot.return_value = (1, obj.pair, "Question", "image", "png", 200, 100, 5)
        with (
            patch.object(ui, "confirm", return_value=True),
            patch.object(ui.time, "monotonic", side_effect=[5, 65]),
        ):
            ui.Guide.send(obj)
        obj.run.assert_not_called()

    def test_operator_must_choose_each_app(self):
        obj = MagicMock()
        obj.busy = False
        with patch.object(ui, "confirm", return_value=False) as dialog:
            ui.Guide.open_app(obj, "terminal")
            dialog.assert_not_called()
            ui.Guide.open_app(obj, "files")
            dialog.assert_called_once()
            obj.run.assert_not_called()

    def test_reply_is_literal_text_with_no_followup_execution(self):
        obj = MagicMock()
        advice = "Open Files"
        ui.Guide.reply(obj, advice)
        obj.say.assert_called_once_with(advice)
        obj.open_app.assert_not_called()
        obj.run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
