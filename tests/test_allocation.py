import unittest
from fractions import Fraction
from allocation import allocate_minor


class AllocationTests(unittest.TestCase):
    def test_equal_split(self):
        self.assertEqual(allocate_minor(1000,{"search":1,"extract":1,"audit":1}),
                         {"audit":334,"extract":333,"search":333})

    def test_signed_symmetry(self):
        w={"A":1,"B":1,"C":1}
        self.assertEqual(allocate_minor(-10,w),{k:-v for k,v in allocate_minor(10,w).items()})

    def test_proportional(self):
        self.assertEqual(allocate_minor(30000,{"search":600,"extract":400}),
                         {"extract":12000,"search":18000})

    def test_highest_remainder(self):
        self.assertEqual(allocate_minor(1,{"A":1,"B":2,"C":3}),{"A":0,"B":0,"C":1})

    def test_mapping_order(self):
        self.assertEqual(allocate_minor(19,{"A":2,"B":3}),allocate_minor(19,{"B":3,"A":2}))

    def test_zero_weight(self):
        self.assertEqual(allocate_minor(7,{"A":0,"B":2}),{"A":0,"B":7})

    def test_zero_amount(self):
        self.assertEqual(allocate_minor(0,{"A":1,"B":2}),{"A":0,"B":0})

    def test_all_zero_rejected(self):
        with self.assertRaises(ValueError): allocate_minor(1,{"A":0})

    def test_empty_mapping_rejected(self):
        with self.assertRaises(ValueError): allocate_minor(1,{})

    def test_negative_weight_rejected(self):
        with self.assertRaises(ValueError): allocate_minor(1,{"A":-1,"B":2})

    def test_float_amount_rejected(self):
        with self.assertRaises(ValueError): allocate_minor(1.0,{"A":1})

    def test_float_weight_rejected(self):
        with self.assertRaises(ValueError): allocate_minor(1,{"A":1.0})

    def test_boolean_weight_rejected(self):
        with self.assertRaises(ValueError): allocate_minor(1,{"A":True})

    def test_blank_target_rejected(self):
        with self.assertRaises(ValueError): allocate_minor(1,{" ":1})

    def test_conservation_and_quota(self):
        for amount in range(-101,102):
            for weights in ({"a":1,"b":3,"c":7},{"a":0,"b":2,"c":2},{"only":1}):
                result=allocate_minor(amount,weights)
                self.assertEqual(sum(result.values()),amount)
                self.assertTrue(all(abs(Fraction(amount*w,sum(weights.values()))-result[k])<1
                                    for k,w in weights.items()))
