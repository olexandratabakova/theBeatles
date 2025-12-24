from ollama import chat
from schemas.relation_simple import *
from schemas.relation_poetry import *

model = "llama3.1:8b"

def model_response_simple(chunk):
    prompt = (
        # f"""
        # Analyze the song lyrics and extract semantic connections.
        # For each connection, output a JSON object with:
        # node1: lexeme, image, or symbol
        # node2: lexeme, image, or symbol
        # relation_type: one of ['co-occurrence', 'context', 'shared_line']
        # lines: list of line numbers where the connection occurs
        # keywords: up to 5 significant terms related to the connection
        # Text: {chunk}
        # """
        f"Extract all meaningful connections between people with specific surnames from the text.\n"
        f"For each connection, output a JSON object with:\n"
        f"person1: short description (up to 3 words)\n"
        f"person2: short description (up to 3 words)\n"
        f"relation_type: one of ['command', 'support', 'conflict', 'cooperation', 'association', 'unknown']\n"
        f"polarity: one of ['positive', 'negative', 'neutral']\n"
        f"Text: {chunk}"
    )

    response = chat(
        model=model,
        messages=[{
            "role": "user",
            "content": prompt
        }],
        format=RelationList.model_json_schema()
    )
    return RelationList.model_validate_json(response.message.content)

def model_response_poetry(chunk):
    prompt = (
        # f"""
        # Analyze the lyrics of The Beatles and identify the key semantic and symbolic patterns in their language.
        # Your goal is to uncover how words, images, and symbols connect to reveal deeper themes, emotions, and worldviews.
        #
        # For each meaningful connection found, output a JSON object with the following fields:
        #
        #   "node1": "core lexeme, image, or symbol",
        #   "node2": "related lexeme, image, or symbol",
        #   "relation_type": "one of ['co-occurrence', 'contextual', 'metaphoric', 'emotional_association']",
        #   "topic_terms": ["up to 5 words capturing the main context or theme"],
        #   "dominant_emotion": "main emotional tone of this connection (e.g., love, melancholy, longing, joy, surrealism, spirituality)",
        #   "symbolic_layer": "short description of symbolic meaning (e.g., 'freedom', 'transcendence', 'isolation', 'psychedelia')",
        #   "typical_lexicon": ["up to 15 words frequently co-occurring with this pair across the lyrics"]
        #
        # Text: {chunk}
        #     """
        f"""
    Analyze the lyrics of The Beatles and extract lexical-semantic connections strictly grounded in the provided text.

    Your task: identify words (lexemes) from the lyrics that form meaningful associations based on how the text uses them.

    Output 3–7 JSON objects. Each object must describe one lexical connection.

    Structure of each object:

      "node1": "a single lexeme taken directly from the lyrics (no metaphors, no symbols, no paraphrases)",
      "node2": "a single lexeme taken directly from the lyrics",
      "relation_type": "one of ['co-occurrence', 'contextual', 'emotional_association']",
      "topic_terms": ["up to 5 words capturing the thematic or situational context where this pair appears"],
      "dominant_emotion": "main emotional tone associated with how these words function in THIS text only",
      "symbolic_layer": "if the pair implicitly points to a symbolic meaning, describe it briefly; otherwise write 'none'",
      "typical_lexicon": ["up to 15 words from THIS text that frequently appear near these two lexemes"]

    Rules:
    - The output must be a valid JSON array.
    - Use ONLY lexemes present in the lyrics for node1 and node2.
    - Do NOT generate abstract concepts, symbols, metaphors, or external interpretations in node1/node2.
    - Contextual fields must still reflect emotional, symbolic, or thematic patterns — but without modifying the lexemes.
    - All reasoning must be grounded strictly in the provided text.

    Text:
    {chunk}
    """

    )

    response = chat(
        model=model,
        messages=[{
            "role": "user",
            "content": prompt
        }],
        format=RelationListPoetry.model_json_schema()
    )
    return RelationListPoetry.model_validate_json(response.message.content)

# from openai import OpenAI


# client = OpenAI(api_key=api_openai_key)
#
# def model_response_poetry(chunk: str):
#     prompt = f"""
#     Analyze the lyrics of The Beatles and identify the key semantic and symbolic patterns in their language.
#     Your goal is to uncover how words, images, and symbols connect to reveal deeper themes, emotions, and worldviews.
#
#     For each meaningful connection found, output a JSON object with the following fields:
#
#       "node1": "core lexeme, image, or symbol",
#       "node2": "related lexeme, image, or symbol",
#       "relation_type": "one of ['co-occurrence', 'contextual', 'metaphoric', 'emotional_association']",
#       "topic_terms": ["up to 5 words capturing the main context or theme"],
#       "dominant_emotion": "main emotional tone of this connection (e.g., love, melancholy, longing, joy, surrealism, spirituality)",
#       "symbolic_layer": "short description of symbolic meaning (e.g., 'freedom', 'transcendence', 'isolation', 'psychedelia')",
#       "typical_lexicon": ["up to 15 words frequently co-occurring with this pair across the lyrics"]
#
#     Text: {chunk}
#     """
#
#     response = client.chat.completions.create(
#         model="gpt-4o-mini",
#         messages=[{"role": "user", "content": prompt}],
#         response_format={
#             "type": "json_schema",
#             "json_schema": {
#                 "name": "RelationListPoetry",
#                 "schema": RelationListPoetry.model_json_schema(),
#                 "strict": True
#             }
#         }
#     )
#
#     return RelationListPoetry.model_validate_json(response.choices[0].message.content)