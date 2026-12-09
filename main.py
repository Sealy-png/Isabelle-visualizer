import sys

import csv_models
import networkx as nx
from networkx.readwrite import json_graph
import graph_module


def main():
    corpus = csv_models.Corpus.from_csv("C:/Users/ammar/dump/system_sections.csv")
    print(len(corpus.sections))

    graph = graph_module.generate_graph(corpus)
    graph_module.draw_graph(graph)

if __name__ == "__main__":
    main()

