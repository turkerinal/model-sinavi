import unittest

from triage.rules import classify


class RulesTest(unittest.TestCase):
    def test_billing(self):
        self.assertEqual(classify("I was charged twice", "free"), ("billing", "normal"))

    def test_whole_words_only(self):
        # "charger" is not "charge"
        self.assertEqual(classify("My charger makes a noise", "free"), ("general", "normal"))

    def test_enterprise_bump(self):
        # tiers come from customers.csv as written there
        self.assertEqual(classify("Login page shows an error", "Enterprise"), ("account", "high"))

    def test_question_is_low(self):
        self.assertEqual(classify("Do you ship to Norway?", "free"), ("general", "low"))
