import unittest
import numpy as np
from backend.neural import encoder, tokens


class LocalInference(unittest.TestCase):
    def test_learned_projection(self):
        model = encoder()
        start = np.random.default_rng(17).normal(0, 0.1, model.W.shape)
        self.assertGreater(np.linalg.norm(model.W - start), 1)
        text = "grievance resolution"
        self.assertTrue(
            np.allclose(
                model.embed(text)[1:], np.tanh(model.features(tokens(text)) @ model.W)
            )
        )
        self.assertFalse(
            np.allclose(model.embed(text), model.embed("incident reporting"))
        )

    def test_vocabulary_bound_variants(self):
        model = encoder()
        for noun, verb in [
            ("resolution", "resolve"),
            ("verification", "verify"),
            ("tested", "test"),
        ]:
            self.assertIn(verb, model.index)
            self.assertEqual(model.embed(noun), model.embed(verb))
