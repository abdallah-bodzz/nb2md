# tests/fixtures/

Place real `.ipynb` notebooks here for integration testing.

`tests/test_core.py::TestFixtures` will automatically pick them up and verify
they convert without crashing. No assertions beyond "it works and returns
non-empty output" — edge-case validation belongs in the unit tests above.

Suggested fixtures to add:
- A simple notebook (markdown + code cells only)
- A notebook with plot outputs (to verify image placeholder logic)
- A notebook with errors (to verify traceback rendering)
- A notebook with mixed output types (DataFrames, widgets, etc.)
