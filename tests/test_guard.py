# Tests for the guard that stops the AI from touching approval records (Task 4).
import unittest

from tests._path import ROOT  # noqa: F401  (puts the scripts folder on the path)
import guard


def tool(name, **tool_input):
    return {"tool_name": name, "tool_input": tool_input}


class GuardTest(unittest.TestCase):
    def assert_blocked(self, payload):
        message = guard.check(payload)
        self.assertIsNotNone(message)
        self.assertIn("Only the owner can create or change approval records", message)

    def test_blocks_write_to_decision_json(self):
        self.assert_blocked(tool("Write", file_path="/x/packages/heart-blood-flow/v1/decision.json", content="{}"))

    def test_blocks_edit_of_approval_sheet(self):
        self.assert_blocked(tool("Edit", file_path="packages/heart-blood-flow/v1/07-approval-sheet.md",
                                 old_string="Decision: ", new_string="Decision: approve"))

    def test_blocks_multiedit_of_decision_log(self):
        self.assert_blocked(tool("MultiEdit", file_path="/x/packages/decision-log.md", edits=[]))

    def test_blocks_notebook_edit(self):
        self.assert_blocked(tool("NotebookEdit", notebook_path="/x/v1/decision.json", new_source=""))

    def test_blocks_bash_running_record_decision(self):
        self.assert_blocked(tool("Bash", command="python3 medical-content/scripts/record_decision.py packages/x/v1"))

    def test_blocks_bash_touching_sheet(self):
        self.assert_blocked(tool("Bash", command="sed -i '' 's/Decision: /Decision: approve/' packages/x/v1/07-approval-sheet.md"))

    def test_blocks_bash_touching_decision_json(self):
        self.assert_blocked(tool("Bash", command="echo '{}' > packages/x/v1/decision.json"))

    def test_blocks_bash_touching_log(self):
        self.assert_blocked(tool("Bash", command="echo row >> packages/decision-log.md"))

    def test_allows_normal_lesson_edit(self):
        self.assertIsNone(guard.check(tool("Edit", file_path="packages/x/v1/03-lesson.md", old_string="a", new_string="b")))

    def test_allows_running_mcl_sheet(self):
        self.assertIsNone(guard.check(tool("Bash", command="python3 medical-content/scripts/mcl.py sheet heart-blood-flow packages/heart-blood-flow/v1")))

    def test_allows_other_tools(self):
        self.assertIsNone(guard.check(tool("Read", file_path="packages/x/v1/decision.json")))


if __name__ == "__main__":
    unittest.main()
