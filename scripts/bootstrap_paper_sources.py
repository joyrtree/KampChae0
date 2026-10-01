"""Fetch/verify source pins without installing legacy applications."""
import json
from kamp.paper_code import prepare_sources
if __name__=='__main__':print(json.dumps(prepare_sources(),indent=2))
