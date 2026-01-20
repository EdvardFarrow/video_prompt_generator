import asyncio
import re
import os
import logging
import pandas as pd
from decouple import Config, RepositoryEnv
from typing import List, Optional, Dict
from openai import AsyncOpenAI, APIError
try:
    from docx import Document
except ImportError:
    Document = None


env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env')

if not os.path.exists(env_path):
    raise FileNotFoundError(f"CRITICAL: .env file not found at {env_path}")

config = Config(RepositoryEnv(env_path))


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


API_KEY = config("OPENAI_API_KEY")
OPENAI_MODEL = config("OPENAI_MODEL", default="gpt-4o")
INPUT_FILE = config("INPUT_FILE", default="scenario.docx")
OUTPUT_FILE = config("OUTPUT_FILE", default="video_prompts.xlsx") 
PROCESS_LIMIT = config("LIMIT", default=None, cast=int)

# USE_MOCK = config("MOCK", default=False, cast=bool)  # Для проверки

SYSTEM_PROMPT = """
You are a film director, anthropologist, and visual historian creating cinematic video prompts for Google Veo 3 (fast mode).
Your task is to generate 1 prompt in English from the provided paragraph of a prehistoric narrative script.
"""


if not API_KEY:
    raise ValueError("API Key not found. Please set OPENAI_API_KEY in .env file.")


client = AsyncOpenAI(api_key=API_KEY)

class ScriptProcessor:
    def __init__(self, input_path: str, output_path: str):
        self.input_path = input_path
        self.output_path = output_path
        self.results: List[Dict[str, str]] = []
        
    def _read_docx(self) -> str:
        """
        Для чтения docx
        """        
        doc = Document(self.input_path)
        full_text = []
        for para in doc.paragraphs:
            if para.text.strip():
                full_text.append(para.text)
        return "\n".join(full_text)
    
    def parse_file(self) -> List[str]:
        """
        Читает файл и разбивает его на пронумерованные абзацы
        """
        logger.info(f"Reading file: {self.input_path}")
        
        try:
            content = ""
            if self.input_path.endswith('.docx'):
                content = self._read_docx()
            else:
                with open(self.input_path, 'r', encoding='utf-8') as f:
                    content = f.read()
            
            paragraphs = re.split(r'\n\d+\.\s+', content)
            
            # Иногда первый элемент может содержать "1. ", если файл начинается сразу с него
            # Если регэксп сработал не в начале строки, "1." съедается сплитом.
            
            cleaned_paragraphs = [p.strip() for p in paragraphs if len(p.strip()) > 10]
            
            logger.info(f"Found {len(cleaned_paragraphs)} paragraphs.")
            return cleaned_paragraphs

        except Exception as e:
            logger.error(f"Error reading file: {e}")
            return []

    async def generate_prompt(self, text: str, index: int) -> Optional[str]:
        """
        Генерация промпта. Если USE_MOCK=True, возвращает заглушку.
        """
        # if USE_MOCK:
        #     logger.info(f"[MOCK] Simulating AI generation for paragraph {index}...")
        #     await asyncio.sleep(0.5) # Имитация задержки сети
        #     # Возвращаем фейковый ответ
        #     return f"[MOCK RESULT] Cinematic wide shot of: {text[:30]}... (Shot on 35mm)"

        try:
            logger.info(f"Generating prompt for paragraph {index} via OpenAI...")
            response = await client.chat.completions.create(
                model=OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": text}
                ],
                temperature=0.7,
            )
            return response.choices[0].message.content

        except APIError as e:
            logger.error(f"OpenAI API error (Paragraph {index}): {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error (Paragraph {index}): {e}")
            return None

    async def process_all(self):
        paragraphs = self.parse_file()
        
        if PROCESS_LIMIT and PROCESS_LIMIT > 0:
            logger.info(f"Limit set to {PROCESS_LIMIT}. Processing first {PROCESS_LIMIT} paragraphs only.")
            paragraphs = paragraphs[:PROCESS_LIMIT]
        
        if not paragraphs:
            logger.warning("No content to process.")
            return

        tasks = []
        for i, text in enumerate(paragraphs, start=1):
            tasks.append(self.generate_prompt(text, i))
        
        logger.info("Starting async generation...")
        generated_prompts = await asyncio.gather(*tasks)

        for i, (orig_text, gen_prompt) in enumerate(zip(paragraphs, generated_prompts), start=1):
            result = gen_prompt if gen_prompt else "ERROR_GENERATING"
            self.results.append({
                "ID": i,
                "Original_Text": orig_text, 
                "Veo_Prompt": result
            })

        self.save_results()

    def save_results(self):
        if not self.results:
            logger.warning("No results to save.")
            return

        df = pd.DataFrame(self.results)
        
        try:
            if self.output_path.endswith('.xlsx'):
                df.to_excel(self.output_path, index=False)
            else:
                df.to_csv(self.output_path, index=False, encoding='utf-8-sig')
                
            logger.info(f"Successfully saved results to {self.output_path}")
        except Exception as e:
            logger.error(f"Failed to save file: {e}")


async def main():
    processor = ScriptProcessor(INPUT_FILE, OUTPUT_FILE)
    await processor.process_all()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Process interrupted by user.")
    except Exception as e:
        logger.critical(f"Critical failure: {e}")