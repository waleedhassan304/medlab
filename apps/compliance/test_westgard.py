from django.test import SimpleTestCase

from apps.compliance.westgard import PASS, REJECT, WARN, evaluate, z_score


class WestgardTests(SimpleTestCase):
    def test_z_score_matches_spec_example(self):
        # spec page 24: mean 125.0, SD 4.2, value 129.8 gives z = +1.14
        self.assertEqual(str(z_score('129.8', '125.0', '4.2')), '1.14')

    def test_pass(self):
        self.assertEqual(evaluate(0.5, [0.2, -0.1])[0], PASS)

    def test_1_2s_warns(self):
        self.assertEqual(evaluate(2.33, [0.1])[0], WARN)

    def test_1_3s_rejects(self):
        self.assertEqual(evaluate(3.2, [])[0], REJECT)

    def test_2_2s_rejects_same_side_only(self):
        self.assertEqual(evaluate(2.2, [2.1])[0], REJECT)
        self.assertNotEqual(evaluate(2.2, [-2.1])[1][:4], '2_2s')

    def test_r_4s_rejects_opposite_extremes(self):
        status, text = evaluate(2.5, [-2.2])
        self.assertEqual(status, REJECT)
        self.assertTrue(text.startswith('R_4s'))

    def test_4_1s_rejects(self):
        self.assertEqual(evaluate(1.2, [1.1, 1.3, 1.5])[1][:4], '4_1s')

    def test_10x_rejects(self):
        self.assertEqual(evaluate(0.3, [0.2] * 9)[1][:4], '10_x')

    def test_zero_sd_is_error(self):
        with self.assertRaises(ValueError):
            z_score(1, 1, 0)
