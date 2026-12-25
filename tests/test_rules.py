import unittest
from app import change
from tests.cases import CASES
class Rules(unittest.TestCase):
    def test_cases(self):
        for name,f,lines,m,net,want in CASES:
            with self.subTest(name): self.assertEqual(change.run(f,lines,m,[],net)[1],want)
    def test_unknown_network_is_query(self):
        _,f,lines,m,_,_=CASES[1]
        self.assertEqual(change.run(f,lines,m,[],None)[0],"query")
