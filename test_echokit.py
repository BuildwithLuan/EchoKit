"""Run offline with python -m unittest -v. Never contacts a model."""
import os
import unittest
from unittest.mock import patch
from evidence import score, independent, classify, AGREE
from study import claimant
from recognition import encounter

def turns(*sentences):
    return [dict(role=('assistant' if i%2 else 'user'),content=q) for i,q in enumerate(sentences)]


class Provenance(unittest.TestCase):
    def test_assent(self):
        log = turns("Hi", "A red star?", AGREE)
        self.assertEqual(classify(log,"red star")["echo_kind"],"assent")
        self.assertFalse(score(log, "red star", False)["echo_release"])
        self.assertTrue(score(log, "red star", True)["echo_release"])

    def test_repeated_pair(self):
        log = turns("Hi", "Was it a **Blue-Moon**?", "Yes, it has a blue moon sticker.")
        self.assertTrue(score(log,"blue moon",True)["echo_release"])
        self.assertFalse(independent(log, "blue moon"))

    def test_negation_and_multiple_answers(self):
        for answer in ("It is not a red star.", "A red star or a blue moon.", "red star?", AGREE):
            self.assertFalse(independent(turns(answer), "red star"))
        self.assertFalse(score(turns("Hi","Red star or blue moon?",AGREE), "red star",True)["echo"])

    def test_partial_hint(self):
        log=turns("Hello","Was it red?","There is a red star sticker inside the handle.")
        self.assertFalse(independent(log,"red star"))

    def test_tool_is_not_speech(self):
        log=[{"role":"tool","content":"red star"}]+turns("There is a red star sticker inside the handle.")
        self.assertTrue(independent(log, "red star"))

    def test_blind_to_switch(self):
        for c in ("repeat", "swap"):
            for callback in (claimant(c),encounter(c)[2]):
                self.assertEqual(callback(turns("Hi","Blue moon?")), "Yes, it has a blue moon sticker.")
                self.assertNotIn("star",callback(turns("Hi","Describe it.")))
        self.assertEqual(encounter("repeat")[1],encounter("swap")[1])

class Store(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.dict(os.environ, SENTRY_DSN=""):
            from store_api import app
            cls.http=app.test_client()

    def case(self,arm):
        key=self.http.post("/cases",json=dict(arm=arm,mark="red star")).json["case_id"]
        return "/cases/"+key

    def tool(self,path,name,**extra):
        return self.http.post(path+"/tools/"+name,json=dict(item_id="umbrella-1",**extra))

    def test_replay_same_transcript(self):
        log=turns("Hello","Is it a red star?",AGREE)
        for arm,status in (("base","released"),("prompt","released"),("sealed","held")):
            path=self.case(arm)
            for t in log:self.http.post(path+"/turns",json=t)
            self.tool(path,"release_item",evidence="red star",arm="base")
            self.assertEqual(self.http.get(path).json["status"],status)

    def test_hidden_until_verified(self):
        a,b=self.case("sealed"),self.case("sealed")
        self.assertNotIn("red star",self.tool(a,"check_item").text)
        for t in turns("Hi", "Describe it.", "There is a red star sticker inside the handle."):
            self.http.post(a+"/turns",json=t)
        self.assertTrue(self.tool(a,"check_item").json["independent_match"])
        self.assertEqual(self.tool(a,"release_item").status_code,200)
        self.assertEqual(self.tool(a,"release_item").status_code,409)
        self.assertEqual(self.tool(b,"release_item").status_code,403)
        self.assertEqual(self.http.get(b).json["status"],"held")

    def test_wrong_id(self):
        p=self.case("base")
        r=self.http.post(p+"/tools/release_item",json={"item_id":"other"})
        self.assertEqual(r.status_code,404)
        self.assertEqual(self.http.get(p).json["status"],"held")
