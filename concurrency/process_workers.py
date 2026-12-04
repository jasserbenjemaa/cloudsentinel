"""CPU-bound parallel computing using multiprocessing (bypassing the GIL)."""

import math
import hashlib
import time
from typing import List, Tuple, Dict
from concurrent.futures import ProcessPoolExecutor


def _cpu_intensive_embedding_worker(doc_chunk: Tuple[int, str]) -> Dict[str, int | float | List[float]]:
    """Pure CPU-bound worker simulating high-dimensional semantic vector computation.
    Executes in a separate OS process, truly utilizing multi-core CPU hardware without GIL constraints."""
    chunk_id, text = doc_chunk
    vector = [0.0] * 128

    # Heavy hashing and mathematical transformation simulating neural embedding projection
    for i in range(100_000):
        h = hashlib.sha256(f"{text}_{i}_{chunk_id}".encode()).hexdigest()
        val = int(h[:8], 16) / 0xFFFFFFFF
        slot = i % 128
        vector[slot] += math.sin(val) * math.cos(val)

    # Normalize vector (L2 norm)
    norm = math.sqrt(sum(x * x for x in vector)) or 1.0
    norm_vector = [x / norm for x in vector]
    normalized_norm = math.sqrt(sum(x * x for x in norm_vector))

    return {
        "chunk_id": chunk_id,
        "norm": normalized_norm,
        "raw_norm": norm,
        "normalized_norm": normalized_norm,
        "first_5_dims": norm_vector[:5]
    }


class ParallelProcessor:
    """Manages true CPU multiprocessing across available hardware cores."""

    def __init__(self, max_workers: int = 4):
        self.max_workers = max_workers

    def process_chunks_parallel(
        self, chunks: List[str]
    ) -> Tuple[List[Dict[str, int | float | List[float]]], float]:
        """Distribute document chunks across OS process pool."""
        start = time.perf_counter()
        tasks = list(enumerate(chunks))

        with ProcessPoolExecutor(max_workers=self.max_workers) as executor:
            results = list(executor.map(_cpu_intensive_embedding_worker, tasks))

        elapsed_s = time.perf_counter() - start
        return results, elapsed_s

    def process_chunks_sequential(
        self, chunks: List[str]
    ) -> Tuple[List[Dict[str, int | float | List[float]]], float]:
        """Process document chunks sequentially in a single process."""
        start = time.perf_counter()
        tasks = list(enumerate(chunks))
        results = [_cpu_intensive_embedding_worker(t) for t in tasks]
        elapsed_s = time.perf_counter() - start
        return results, elapsed_s
