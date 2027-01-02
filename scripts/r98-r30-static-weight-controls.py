"""Static controls adapted from ORT test_quant_util.test_compute_scale_zp (MIT)."""
from io import BytesIO
from pathlib import Path
import runpy
import struct
import unittest


compare = runpy.run_path(str(Path(__file__).with_name("r98-r30-static-weight-comparison.py")))["compare"]


class TestQuantUtil(unittest.TestCase):
    def check_pair(self, signed, values, scale, zp, reduced=False):
        # Same [-1, 2] range as upstream, with exact encoded payloads.
        src = BytesIO(struct.pack("<ff", -1, 2))
        dst = BytesIO(values + struct.pack("<f", scale) + zp)
        dims, kind = ((1,), 3) if signed else ((), 2)
        return compare(src, dst, ((2, 1), 1, 9, 0, 8), ((2, 1), kind, 9, 0, 2),
                       (dims, 1, 4, 2, 4), (dims, kind, 5, 6, len(zp)), signed, reduced)

    def test_signed(self):
        self.assertEqual(self.check_pair(True, bytes([192, 127]), 2/127, bytes([0]))["differences"], 0)

    def test_unsigned(self):
        self.assertEqual(self.check_pair(False, bytes([64, 255]), 4/255, bytes([128, 1]))["differences"], 0)

    def test_reduced(self):
        self.assertEqual(self.check_pair(True, bytes([224, 64]), 2/64, bytes([0]), True)["differences"], 0)

    def test_wrong_output(self):
        with self.assertRaisesRegex(ValueError, "1 encoded elements differ"):
            self.check_pair(True, bytes([225, 64]), 2/64, bytes([0]), True)

    def test_wrong_scale(self):
        with self.assertRaisesRegex(AssertionError, "scale mismatch"):
            self.check_pair(True, bytes([224, 64]), 2/127, bytes([0]), True)

    def test_wrong_zero_point(self):
        with self.assertRaisesRegex(AssertionError, "zero point mismatch"):
            self.check_pair(False, bytes([64, 255]), 4/255, bytes([127]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
