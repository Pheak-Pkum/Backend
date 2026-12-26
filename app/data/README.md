# Dictionary data

`SBBICkm_KH.txt` is the Khmer headword list distributed with the `interscript/khmer-dict-spice` project. That project identifies the Chuon Nath dictionary data as digitized by the Open Institute through the USAID-funded SPICE program and says the data is offered under GNU LGPL version 2.1. The upstream project and its license are at <https://github.com/interscript/khmer-dict-spice>.

The upstream repository names this exact file and states the license, so redistribution is permitted subject to LGPL 2.1 terms. The full license text is included as `LICENSE.LGPL-2.1`. Preserve this attribution and license with redistributed copies. The upstream description credits the Open Institute / SPICE program; Chuon Nath's dictionary was published by the Buddhist Institute, Cambodia.

The checked-in text file contains one Khmer headword per line. It does **not** include definitions. The importer can retain a definition from tab- or colon-separated rows when such a licensed source is provided, but importing this file leaves `khmer_definition` empty. Do not describe this list as a definitions dataset.
