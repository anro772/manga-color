# Manga Colorizer

Python CLI that colorizes black-and-white manga pages using Google's Gemini API via Vertex AI Express.

## Setup

1. Get a Vertex AI Express API key from [Google Cloud Console](https://console.cloud.google.com/) (Vertex AI > API Keys)
2. Create a `.env` file:
   ```
   GEMINI_API_KEY=your-vertex-express-key
   ```
3. Download manga chapters using [HakuNeko](https://hakuneko.download/) (1,200+ supported sites) as raw images

## Usage

### Single page

```bash
python src/main.py input/page001.png
python src/main.py colorize input/page001.png -o output/page001.png --series "Bleach" --chapter "001"
```

### Batch (folder or CBZ)

```bash
# Colorize a chapter folder
python src/main.py batch "./input/Chainsaw Man/Chapter 150" \
  --series "Chainsaw Man" --chapter "150" \
  -o "./output/Chainsaw Man/Chapter 150"

# Colorize a CBZ archive
python src/main.py batch ./input/volume01.cbz --series "Bleach"
```

### Parallel processing

Run multiple chapters in separate terminals:

```bash
# Terminal 1
python src/main.py batch "./input/Chainsaw Man/Chapter 151" -o "./output/Chainsaw Man/Chapter 151" --series "Chainsaw Man"

# Terminal 2
python src/main.py batch "./input/Chainsaw Man/Chapter 152" -o "./output/Chainsaw Man/Chapter 152" --series "Chainsaw Man"
```

## Features

- Accepts PNG, JPG, JPEG, WEBP images (sent in native format, no conversion)
- Extracts CBZ archives automatically
- Skips already-colorized files (safe to resume interrupted runs)
- Auto-retry with exponential backoff on rate limits
- Color guides per series for character color consistency
- Configurable delay between API calls (`--delay`, default 15s)

## Color guides

Drop a JSON file in `color_guides/` matching your series name (e.g., `chainsaw_man.json`) to provide character color references. The guide is included in every prompt for that series, helping keep hair, skin, and clothing colors consistent.

See `color_guides/chainsaw_man.json` for the format.

## Workflow

1. **Download** manga with HakuNeko (select source, chapters, save as images)
2. **Colorize** with batch command (one chapter or many in parallel)
3. **Output** goes to `output/` preserving the folder structure

## Notes

- **Endpoint**: Vertex AI Express (`aiplatform.googleapis.com`) — bills to Google Cloud credits ($300 free trial)
- **Model**: `gemini-3.1-flash-image-preview` (Nano Banana 2) with thinking enabled for better quality
- **Speed**: ~30-50s per page depending on complexity
- **Cost**: ~$0.07 per page
- Vertex AI Express has rate limits (~10 RPM); the retry logic handles this automatically
