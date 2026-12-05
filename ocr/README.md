# ocr

[↑ Parent](../README.md)

## Purpose

A small HTTP service that reads the text of a receipt photo. It answers with every piece of text it
found and the four corners of its box. It only reads text: putting the lines back together and making
sense of them (items, discounts, store, date, total) is done by the API in
[`src/ExpenseExplorer.Api/Receipts/Import/Photo/`](../src/ExpenseExplorer.Api/Receipts/Import/Photo/ReceiptOcr.cs),
not here.

The service is written in Python and runs as its own container next to the API. It uses RapidOCR, which
runs the PaddleOCR models on ONNX Runtime. The models ship inside the `rapidocr` package.

## Contents

- `server.py` — the whole service: an HTTP server on port 8000 with `GET /health` and `POST /ocr`.
- `Dockerfile` — builds the image (`python:3.12-slim`), installs the dependencies, exposes port 8000 and
  adds a health check that calls `/health`.
- `requirements.txt` — pinned dependencies of RapidOCR, with OpenCV in its headless build. `rapidocr`
  itself is installed separately, in the `Dockerfile`.

## Public API

HTTP on port 8000 (`server.py`). Every response is JSON (`application/json; charset=utf-8`).

| Request | Response |
|---|---|
| `GET /health` | `200 {"status": "ok"}` |
| `POST /ocr`, body = the raw image bytes | `200 {"lines": [{"text": "...", "score": 0.987, "box": [[x, y], [x, y], [x, y], [x, y]]}, ...]}` |
| `POST /ocr` with no body (`Content-Length` missing or 0) | `400 {"error": "image missing or too large"}` |
| `POST /ocr` with a body larger than 20 MB (`MAX_IMAGE_BYTES`) | `413 {"error": "image missing or too large"}` |
| `POST /ocr` with a body Pillow cannot open as an image | `415 {"error": "not an image"}` |
| any other path | `404 {"error": "not found"}` |

- `box` lists the corners in this order: top-left, top-right, bottom-right, bottom-left. Coordinates are
  pixels of the photo after EXIF rotation, rounded to integers.
- `score` is the recognition confidence, rounded to 3 decimal places.
- If nothing is found, `lines` is `[]`.

Example:

```sh
curl --data-binary @receipt.jpg http://localhost:8000/ocr
```

## Dependencies and flows

- **Depends on:** RapidOCR `3.9.2` and the packages pinned in `requirements.txt` (ONNX Runtime, Pillow,
  `opencv-python-headless`, NumPy, Shapely, pyclipper and others). It uses only the Python standard
  library for HTTP (`http.server.ThreadingHTTPServer`).
- **Used by:** the API only, through `HttpReceiptOcr`
  ([`ReceiptOcr.cs`](../src/ExpenseExplorer.Api/Receipts/Import/Photo/ReceiptOcr.cs)). The API reads the
  service address from the `Ocr:Url` setting (`Ocr__Url` in the environment) and posts to `<Url>ocr`,
  with a timeout of `Ocr:Timeout`, 2 minutes by default (the code says a large photo takes a while on a
  Raspberry Pi).
  - `docker-compose.yaml` builds the `ocr` service from this folder, sets `Ocr__Url=http://ocr:8000/` for
    the API and publishes no port for the service. Only the API talks to it.
  - The Aspire AppHost ([`src/aspire/AppHost/Program.cs`](../src/aspire/AppHost/Program.cs)) builds the
    same Dockerfile and passes its endpoint to the API as `Ocr__Url`.
  - CI (`.github/workflows/dotnet.yml`, job `ocr-image`) builds the image and checks that `/health`
    answers. Deployment to the Pi waits for this job.
- **Flow of a photo import:** Web uploads the file to the API endpoint → the API rejects files over
  20 MB (`MaxPhotoBytes`) → it posts the bytes to `POST /ocr` → this service rotates the photo according
  to its EXIF data, converts it to RGB and runs RapidOCR → the API takes `text` and `box` of each line,
  rebuilds the printed lines and parses the receipt.
- **How the API maps responses:** `415` becomes the error `Import.NotAnImage`. Any other non-success
  status, a connection failure or a timeout is logged and becomes `Import.OcrUnavailable`. Without
  `Ocr:Url` the API uses `MissingReceiptOcr` and photo import always answers `Import.OcrUnavailable`;
  the rest of the app works.

## Decisions, invariants, pitfalls

- **The 20 MB limit must be equal on both sides.** `MAX_IMAGE_BYTES` in `server.py` and `MaxPhotoBytes`
  in [`ReceiptEndpoints.cs`](../src/ExpenseExplorer.Api/Receipts/ReceiptEndpoints.cs) must be changed
  together. The Web frontend has its own, lower upload limit of 8 MB (`MaxPhotoBytes` in
  `src/ExpenseExplorer.Web/Pages/Receipts.razor`).
- **One photo at a time.** Recognition runs under a lock (`engine_lock`): the server accepts requests in
  threads, but they wait for each other. The code says why: the model already uses every core, and the
  Pi has little memory to spare.
- **`score` stays in the contract**, although the API currently does not read it.
- **The `box` must have 4 corners of 2 numbers each.** The API drops any line whose box does not have
  that shape.
- **The service needs `Content-Length`.** A request without it is treated as an empty body (`400`).
- **OpenCV comes in the headless build.** `rapidocr` is installed with `--no-deps` so that it does not
  pull the full `opencv-python`, which needs graphics libraries; its remaining dependencies are listed by
  hand in `requirements.txt`. When upgrading `rapidocr`, check that list against its new dependencies.
- **Request logging is switched off** (`log_message` does nothing), and RapidOCR logs only warnings and
  above. Why request logging is off: Not documented.
- **Choice of `http.server` and RapidOCR/PaddleOCR.** Both were picked by Claude when the service was
  written; the criterion was that it worked on the scanned receipts the owner wanted to read.
- **Known limit:** at the moment only receipts from Dino are recognised well.
