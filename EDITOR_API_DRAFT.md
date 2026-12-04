# Editor integration draft (P02 review required)

Browser SVG editor and Flask HTTP adapter. From the integrated repository root, install `python -m pip install -r requirements.txt` in your project virtual environment and run `python server.py`. Open http://127.0.0.1:8000/.

The server imports `layout_api` (P01) and `storage` (P03) from the shared repository root. The editor-only branch cannot launch the full server until those modules have been integrated. API endpoints: POST /api/layout, POST /api/diagrams, GET /api/diagrams/<diagram_id>. Save/reopen must preserve the edited layout.

Run `python -m unittest discover -s tests -v` for automated checks. The P02 static checks verify packaged assets, sample graph consistency, and Python source syntax. They do not prove browser behavior or full HTTP integration. After integrating all contributions, add real endpoint and browser acceptance tests. Keep runtime saved_diagrams/ out of Git.

Packaging changes: removed nested-module search paths from server.py, excluded embedded copies of P01/P03, added this guide, Flask dependency declaration, and static tests. P02 should review these changes before publishing.
