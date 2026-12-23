"""Keep numpy to one thread. Without this each worker reserves about 750 MB on a laptop with lots of cores."""
import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
