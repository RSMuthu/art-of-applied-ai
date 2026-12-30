"""Backpropagation from scratch: every number remembers how it was made."""

import random


class Value:
    def __init__(self, data, made_from=()):
        self.data = data
        self.made_from = made_from  # pairs: (input, how much I move if it moves by 1)
        self.grad = 0.0  # how much the final error moves if I move by 1

    def __add__(self, other):
        return Value(self.data + other.data, [(self, 1.0), (other, 1.0)])

    def __mul__(self, other):
        return Value(self.data * other.data, [(self, other.data), (other, self.data)])

    def relu(self):
        return Value(max(0.0, self.data), [(self, 1.0 if self.data > 0 else 0.0)])

    def backward(self):
        order, seen = [], set()

        def visit(v):
            if v not in seen:
                seen.add(v)
                for source, _ in v.made_from:
                    visit(source)
                order.append(v)

        visit(self)
        self.grad = 1.0
        for v in reversed(order):  # from the error back to the weights
            for source, slope in v.made_from:
                source.grad += slope * v.grad  # the chain rule


def squared_error(guess, truth):
    off = guess + Value(-truth)
    return off * off


w, b = Value(3.0), Value(-1.0)
error = squared_error(w * Value(2.0) + b, 9.0)
error.backward()
nudged = squared_error(Value(3.001) * Value(2.0) + Value(-1.0), 9.0)
print(f"guess {3.0 * 2.0 - 1.0}, truth 9.0, error {error.data}")
print(f"backward: w {w.grad}, b {b.grad}")
print(f"check:    w {(nudged.data - error.data) / 0.001:.2f} (moved w by 0.001)\n")

random.seed(0)
DATA = [((0, 0), 0), ((0, 1), 1), ((1, 0), 1), ((1, 1), 0)]
hidden = [[Value(random.uniform(-1, 1)) for _ in range(3)] for _ in range(4)]
out = [Value(random.uniform(-1, 1)) for _ in range(5)]


def predict(x):
    layer = [(h[0] * Value(x[0]) + h[1] * Value(x[1]) + h[2]).relu() for h in hidden]
    return sum((o * v for o, v in zip(out, layer)), out[4])


weights = [v for h in hidden for v in h] + out
for step in range(201):
    error = sum((squared_error(predict(x), y) for x, y in DATA), Value(0.0))
    if step % 50 == 0:
        print(f"step {step:3}  error {error.data:.4f}")
    for v in weights:
        v.grad = 0.0
    error.backward()
    for v in weights:
        v.data -= 0.05 * v.grad
print("card, address -> check:", {x: round(predict(x).data, 2) for x, _ in DATA})
