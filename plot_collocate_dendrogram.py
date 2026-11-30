#!/usr/bin/env python3
"""Dendrogram of the collocate lemma embeddings (autism_collocate_embeddings.npy), with threshold lines.

The plotting code is the notebook cell as written (ward linkage, truncate_mode='level', p=10); only the
loading of `emb` and the output path are added.
"""
import numpy as np
import matplotlib
matplotlib.use("Agg")
from scipy.cluster.hierarchy import dendrogram, linkage
import matplotlib.pyplot as plt

emb = np.load("autism_collocate_embeddings.npy")

# Create and plot dendrogram
linkage_matrix = linkage(emb, method='ward')

plt.figure(figsize=(15, 8))
dendrogram(linkage_matrix, truncate_mode='level', p=10)

# Add horizontal lines for different thresholds
test_thresholds = [1.0, 2.0, 3.0, 5.0]
colors = ['red', 'blue', 'green', 'orange']

for threshold, color in zip(test_thresholds, colors):
    plt.axhline(y=threshold, color=color, linestyle='--',
                label=f'Threshold = {threshold}')

#plt.title('Dendrogram - Choose Threshold by Visual Inspection')
#plt.xlabel('Sample Index')
plt.ylabel('Distance')
plt.legend()
plt.savefig('autism_collocate_dendrogram_levels.png', dpi=300, bbox_inches='tight')
