import networkx as nx
import random
import itertools
import matplotlib.pyplot as plt

import csv_models

def generate_nodes(graph):
    for n in range(10):
        graph.add_node(n, weight=random.uniform(0.2, 1.0))

def section_to_node(corpus: csv_models.Corpus, graph):
    for section in corpus.sections:
        graph.add_node(corpus.sections[section], weight=random.uniform(0.2, 1.0))


def generate_edges(graph):
    for _ in range(15):
        a, b = random.sample(range(10), 2)
        graph.add_edge(a, b, pull=random.uniform(0.1, 1.0))


def generate_graph():
    graph = nx.Graph()

    generate_nodes(graph)
    generate_edges(graph)

    return graph

def draw_graph(graph):
    pos = nx.spring_layout(graph, iterations=1000, )
    nx.draw_networkx_nodes(graph, pos, node_size=500)
    nx.draw_networkx_edges(graph, pos, edgelist=list(graph.edges()), )
    nx.draw_networkx_labels(graph, pos, font_size=8)
    plt.axis('off')
    plt.show()