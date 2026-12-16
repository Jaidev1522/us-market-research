"""Paths and settings shared by every script. Override any path with an environment variable."""
import os
ROOT=os.path.dirname(os.path.abspath(__file__))
SEC_DIR=os.environ.get('PC_SEC_DIR',os.path.join(ROOT,'data','sec'))            # EDGAR downloads and parsed filings (public data, large)
BBG_DIR=os.environ.get('PC_BBG_DIR',os.path.join(ROOT,'data','bloomberg'))      # your Bloomberg exports (licensed: never commit)
BBG_VENTURE_DIR=os.environ.get('PC_BBG_VENTURE_DIR',os.path.join(ROOT,'data','bloomberg_venture'))
WORK_DIR=os.environ.get('PC_WORK_DIR',os.path.join(ROOT,'work'))               # model intermediates (contain Bloomberg-derived prices)
BANK_DIR=os.environ.get('PC_BANK_DIR',os.path.join(ROOT,'bank_map'))
OUT_DIR=os.path.join(ROOT,'output')                                            # derived results safe to publish
UA=os.environ.get('SEC_USER_AGENT','Your Name your_email@example.com')         # SEC asks for a contact in every request
for d in (SEC_DIR,WORK_DIR,OUT_DIR): os.makedirs(d,exist_ok=True)
