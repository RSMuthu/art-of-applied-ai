"""How much memory does a model need? Its weights, plus a cache that grows."""

GB = 1e9
BITS = {"16-bit": 16, "8-bit": 8.5, "4-bit": 4.9}  # as in Ollama's files


def weights_gb(parameters, bits):
    return parameters * bits / 8 / GB


def cache_gb(tokens, layers, heads, head_size, bytes_each=2):
    """A key and a value, for every layer, head and token."""
    return 2 * tokens * layers * heads * head_size * bytes_each / GB


MODELS = {  # parameters, layers, key/value heads, size of a head
    "Llama 3.1 8B": (8.03e9, 32, 8, 128),
    "Llama 3.1 70B": (70.6e9, 80, 8, 128),
}

if __name__ == "__main__":
    for name, (parameters, *shape) in MODELS.items():
        print(name)
        for label, bits in BITS.items():
            print(f"  weights at {label:6} {weights_gb(parameters, bits):7.1f} GB")
        for tokens in (4096, 32768, 131072):
            print(f"  cache for {tokens:7,} tokens {cache_gb(tokens, *shape):6.1f} GB")
