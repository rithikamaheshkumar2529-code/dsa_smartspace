# Smart Space

Smart commercial-space repurposing system (Data Structures CA4).

## Run (Windows)
    pip install -r requirements.txt
    python app.py
Open http://127.0.0.1:5000

## Tests and console demo
    python -m unittest discover -s tests -v
    python demo.py

## Use the real Dubai Land Department data (optional)
Download the CSV from the Files tab of huggingface.co/datasets/viewit-ai/full-dubai-pulse, then:
    python -m smartspace.dataset --csv path\to\file.csv --count 150
Restart the app. Without this step the app uses a built-in synthetic sample.

## Screens
- Dashboard (home), Properties (add, edit, delete), Search & sort, Recommendations (with algorithm steps),
  Evaluation history (doubly linked list), Data structures lab (linked-list and BST playgrounds,
  the real tree, graph drawing with BFS/DFS), Complexity report (measured live).

## Layout
- `smartspace/` hand-written structures and algorithms (linked_lists, bst, graph, searching, sorting, recommendation) + service
- `app.py` and `static/index.html`: Flask API and the web front end
- `static/vendor/liquid-glass.js`: glass effect on the dashboard (simple-liquid-glass, MIT), stored locally so it works offline
- `tests/`: automated tests
