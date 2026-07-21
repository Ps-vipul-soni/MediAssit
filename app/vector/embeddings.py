from google import genai
from app.config.settings import settings

# Initialize the Gemini client securely using the API key from settings
client = genai.Client(api_key=settings.GEMINI_API_KEY)

def embed_text(text: str) -> list[float]:
    """
    Generate a vector embedding for the given text using the configured Gemini embedding model.
    """
    result = client.models.embed_content(
        model=settings.EMBEDDING_MODEL,
        contents=text,
    )
    
    # result.embeddings is a list of embeddings (one for each input string)
    # We pass a single string, so we extract the first embedding's values
    return result.embeddings[0].values

def embed_chunks(chunks: list) -> list[list[float]]:
    """
    Batches text chunks and generates embeddings via the Gemini REST API.
    Validates returned dimensions against settings.
    """
    import time
    import requests
    
    all_embeddings = []
    batch_size = settings.EMBEDDING_BATCH_SIZE
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.EMBEDDING_MODEL}:batchEmbedContents?key={settings.GEMINI_API_KEY}"
    
    for i in range(0, len(chunks), batch_size):
        batch = chunks[i:i + batch_size]
        
        requests_payload = [
            {
                "model": f"models/{settings.EMBEDDING_MODEL}",
                "content": {"parts": [{"text": chunk.text}]}
            }
            for chunk in batch
        ]
        
        retries = 0
        while retries < 3:
            response = requests.post(url, json={"requests": requests_payload})
            if response.status_code == 429:
                print(f"Rate limit hit, sleeping for {settings.EMBEDDING_RETRY_BACKOFF} seconds...")
                time.sleep(settings.EMBEDDING_RETRY_BACKOFF)
                retries += 1
                continue
            response.raise_for_status()
            break
            
        data = response.json()
        embeddings_list = data.get("embeddings", [])
        
        for emb in embeddings_list:
            vector = emb.get("values", [])
            assert len(vector) == settings.EMBEDDING_DIMENSION, f"API returned vector of length {len(vector)}, expected {settings.EMBEDDING_DIMENSION}!"
            all_embeddings.append(vector)
            
        # Respect free tier RPM limit
        time.sleep(settings.EMBEDDING_RATE_LIMIT_SLEEP)
        
    return all_embeddings
