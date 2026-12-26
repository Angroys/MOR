# Encoding, hashing and encryption: 20 Python libraries in Blood

Ports for identifiers, checksums, compression and ciphers. Each one covers part of the original, and its repository lists the limits.

[All libraries](../README.md) · [How it was measured](../README.md#how-the-ports-were-measured)

| Library | For | Task measured | Python (ms) | Blood (ms) | All tasks |
| --- | --- | --- | ---: | ---: | --- |
| [base36-blood](../../../../../base36-blood) | Whole numbers as short text with the digits 0-9 and a-z | Write 500 numbers of 63 bits | 0.933 | 0.923 | from 6.1 times slower to 11 times faster |
| [base45-blood](../../../../../base45-blood) | Base45 text, as in the QR codes of health certificates | Encode 500 bytes, one QR code | 0.0887 | 0.00273 | 1.3 to 34 times faster |
| [base58-blood](../../../../../base58-blood) | Base58 text, as in Bitcoin addresses | Encode 500 keys of 32 bytes | 3.81 | 1.07 | 2.0 to 3.8 times faster |
| [base91-blood](../../../../../base91-blood) | Binary data as text with 91 characters, shorter than Base64 | Encode 10 KB | 3.42 | 0.0366 | 5.4 to 94 times faster |
| [bech32-blood](../../../../../bech32-blood) | Bech32 text and segwit addresses, as in Bitcoin | Decode 100 segwit addresses | 4.19 | 0.264 | 4.5 to 25 times faster |
| [cobs-blood](../../../../../cobs-blood) (compiled) | Byte stuffing for serial links (COBS and COBS/R) | Encode a packet of 1,000 bytes | 0.00107 | 0.00224 | from 19 times slower to 1.6 times slower |
| [crccheck-blood](../../../../../crccheck-blood) | CRCs of any kind, by name or by parameters, and simple checksums | Crc16Modbus of 100 messages of 20 bytes | 1.69 | 0.187 | 6.5 to 468 times faster |
| [crcmod-blood](../../../../../crcmod-blood) (compiled) | Checksums (CRC) with any polynomial of 8 to 64 bits | CRC-32C of 1 MB | 1.87 | 0.488 | from 4.8 times slower to 31 times faster |
| [hashids-blood](../../../../../hashids-blood) | Short text for database numbers, such as in links | Encode 500 numbers | 9.26 | 1.99 | 4.6 to 16 times faster |
| [hpack-blood](../../../../../hpack-blood) | Compression of HTTP/2 headers | Encode the first request, 10 headers | 0.0795 | 0.0141 | 1.7 to 6.3 times faster |
| [luhn-blood](../../../../../luhn-blood) | Luhn check digits, as on bank cards | Check 500 card numbers | 1.5 | 0.413 | 3.6 to 78 times faster |
| [lzstring-blood](../../../../../lzstring-blood) | Compression of text into text, such as for links and browser storage | Compress 8 KB of JSON to Base64 | 3.61 | 0.128 | 4.3 to 151 times faster |
| [ppdeep-blood](../../../../../ppdeep-blood) | Fuzzy hashes that show how alike two files are, compatible with ssdeep | Hash 50 KB | 38.3 | 0.502 | 20 to 208 times faster |
| [pyaes-blood](../../../../../pyaes-blood) | AES encryption without other packages | CTR mode, 16 KB with a 256-bit key | 43.1 | 0.122 | 17 to 353 times faster |
| [pydes-blood](../../../../../pydes-blood) | The old ciphers DES and Triple DES | Encrypt 1 KB with DES in CBC mode | 33.7 | 0.0157 | 18 to 2,144 times faster |
| [pyscrypt-blood](../../../../../pyscrypt-blood) | The scrypt function, which turns a password into a key | One key with N=128, r=8 | 130 | 0.279 | 61 to 466 times faster |
| [python-ulid-blood](../../../../../python-ulid-blood) | Sortable unique identifiers (ULID) | Read 500 ULIDs | 2.38 | 1.04 | 1.6 to 2.3 times faster |
| [shortuuid-blood](../../../../../shortuuid-blood) | Short, readable text for UUIDs | Encode 500 UUIDs | 1.78 | 1.18 | 1.1 to 2.9 times faster |
| [sqids-blood](../../../../../sqids-blood) | Short text for numbers without offensive words, the successor of Hashids | Encode 500 numbers | 5.48 | 2.06 | 1.2 to 12 times faster |
| [varint-blood](../../../../../varint-blood) | Whole numbers in as few bytes as needed, as in Protocol Buffers | Encode 500 numbers of up to 28 bits | 0.29 | 0.377 | from 1.3 times slower to 1.4 times faster |

"Compiled" means that the original already uses compiled code.
