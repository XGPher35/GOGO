"""Local text-embedding helper for score_ideas.py (FastEmbed, ONNX, CPU). Cache: cache/emb_cache.npz keyed by sha1(model|text)."""
import hashlib, os
import numpy as np

class Embedder:
    def __init__(self, cache_dir, model='BAAI/bge-small-en-v1.5'):
        self.model_name, self.path = model, os.path.join(cache_dir, 'emb_cache.npz')
        self.vecs, self._m, self._dirty = {}, None, False
        if os.path.exists(self.path):
            z = np.load(self.path, allow_pickle=False)
            self.vecs = dict(zip(z['keys'].tolist(), z['vecs']))
    def key(self, t): return hashlib.sha1((self.model_name + '|' + t).encode('utf-8')).hexdigest()
    def embed(self, texts):
        need = sorted({t for t in texts if self.key(t) not in self.vecs})
        if need:
            from fastembed import TextEmbedding
            if self._m is None: self._m = TextEmbedding(self.model_name, cache_dir=os.path.join(os.path.dirname(self.path), 'model'), threads=2)
            for t, v in zip(need, self._m.embed(need, batch_size=32)):
                self.vecs[self.key(t)] = np.asarray(v, dtype=np.float32)
            self._dirty = True
        M = np.stack([self.vecs[self.key(t)] for t in texts]) if texts else np.zeros((0, 384), np.float32)
        return M / np.maximum(np.linalg.norm(M, axis=1, keepdims=True), 1e-9)
    def save(self):
        if self._dirty:
            ks = list(self.vecs)
            np.savez(self.path, keys=np.array(ks), vecs=np.stack([self.vecs[k] for k in ks]))
