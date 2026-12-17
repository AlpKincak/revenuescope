"""A small deterministic random source built on SHA-256, independent of Python's ``random`` implementation."""

import hashlib

ALPHABET = "abcdefghijklmnopqrstuvwxyz0123456789"


class Rng:
    def __init__(self, seed: str | bytes):
        self._seed = seed.encode("utf-8") if isinstance(seed, str) else seed
        self._counter = 0

    def fork(self, label: str) -> "Rng":
        return Rng(hashlib.sha256(self._seed + b"/" + label.encode("utf-8")).digest())

    def _u64(self) -> int:
        self._counter += 1
        digest = hashlib.sha256(self._seed + self._counter.to_bytes(8, "big")).digest()
        return int.from_bytes(digest[:8], "big")

    def below(self, n: int) -> int:
        if n <= 0:
            raise ValueError("n must be positive")
        limit = (1 << 64) - ((1 << 64) % n)
        while True:
            x = self._u64()
            if x < limit:
                return x % n

    def between(self, lo: int, hi: int) -> int:
        """Uniform integer in [lo, hi]."""
        return lo + self.below(hi - lo + 1)

    def chance(self, p: float) -> bool:
        return self._u64() < int(p * (1 << 64))

    def choice(self, seq):
        return seq[self.below(len(seq))]

    def weighted(self, pairs):
        total = sum(w for _, w in pairs)
        x = self.below(total)
        for item, w in pairs:
            if x < w:
                return item
            x -= w
        raise AssertionError

    def shuffle(self, items: list) -> list:
        items = list(items)
        for i in range(len(items) - 1, 0, -1):
            j = self.below(i + 1)
            items[i], items[j] = items[j], items[i]
        return items

    def sample(self, seq, k: int) -> list:
        return self.shuffle(list(seq))[:k]

    def token(self, length: int = 6) -> str:
        first = ALPHABET[self.below(26)]
        return first + "".join(ALPHABET[self.below(len(ALPHABET))] for _ in range(length - 1))
