"""An unpickler for the 3DPW label files that loads only NumPy types."""
import pickle
class U(pickle.Unpickler):
    def find_class(self, m, n):
        if m.split(".")[0] in ("numpy",) or (m, n) == ("_codecs", "encode"): return super().find_class(m, n)
        raise pickle.UnpicklingError(f"blocked {m}.{n}")
