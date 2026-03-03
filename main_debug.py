#!/usr/bin/env python3
"""Interactive mode with debug logging enabled."""

import os
# Enable debug logging BEFORE any imports
os.environ['DD_TRACE_DEBUG'] = 'true'

# Now import the main script
from main import main

if __name__ == "__main__":
    main()
