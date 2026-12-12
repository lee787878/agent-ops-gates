import unittest

from agent_ops_gates import check_text


class CheckTextTests(unittest.TestCase):
    def test_clean_copy_passes(self) -> None:
        text = "英伟达的订单还在增长。\n真正的问题是，增长能不能覆盖估值？"
        self.assertEqual(check_text(text), [])

    def test_markdown_list_marker_is_reported(self) -> None:
        findings = check_text("结论如下\n- 第一条")
        self.assertEqual([item.rule for item in findings], ["markdown-list-marker"])
        self.assertEqual(findings[0].line, 2)

    def test_internal_language_and_draft_number_are_reported(self) -> None:
        findings = check_text("01稿已进本地库，SRC 里写了口径不同。")
        self.assertEqual(
            [item.rule for item in findings],
            ["draft-number", "internal-term", "internal-term", "internal-term"],
        )

    def test_engagement_cta_is_reported(self) -> None:
        findings = check_text("觉得有用就点赞转发，关注我看下一条。")
        self.assertEqual(
            [item.match for item in findings],
            ["点赞", "转发", "关注我"],
        )

    def test_custom_terms_and_disabled_rules(self) -> None:
        findings = check_text(
            "- 内部代号 Alpha",
            internal_terms=["内部代号"],
            disabled_rules=["markdown-list-marker"],
        )
        self.assertEqual([item.rule for item in findings], ["internal-term"])

    def test_emoji_check_is_opt_in(self) -> None:
        self.assertEqual(check_text("增长很快 🚀"), [])
        findings = check_text("增长很快 🚀", check_emoji=True)
        self.assertEqual([item.rule for item in findings], ["emoji"])


if __name__ == "__main__":
    unittest.main()
