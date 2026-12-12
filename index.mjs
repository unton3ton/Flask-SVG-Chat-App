// npm install cheerio
// node index.mjs

import * as cheerio from 'cheerio';

const LIMIT = 13;
const HEADERS = {
  'User-Agent': 'Mozilla/5.0 (compatible; ModelWatcher/1.0; +https://example.com)',
  'Accept': 'application/json, text/html;q=0.9',
};

async function fetchOk(url, { timeoutMs = 15000, ...options } = {}) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetch(url, {
      ...options,
      signal: controller.signal,
      headers: { ...HEADERS, ...options.headers },
    });
    if (!res.ok) throw new Error(`HTTP ${res.status} ${res.statusText} — ${url}`);
    return res;
  } finally {
    clearTimeout(timer);
  }
}

async function getNewHFModels(limit = LIMIT) {
  const url =
    `https://huggingface.co/api/models?sort=createdAt&direction=-1&limit=${limit}`;
  const res = await fetchOk(url);
  const models = await res.json();
  return models.map((m) => ({
    name: m.id,
    description: m.pipeline_tag || 'без тега',
    link: `https://huggingface.co/${m.id}`,
  }));
}

async function getNewOllamaModels(limit = LIMIT) {
  // Селекторы привязаны к текущей вёрстке ollama.com — при редизайне поправить.
  const url = 'https://ollama.com/library?o=newest';
  const res = await fetchOk(url);
  const $ = cheerio.load(await res.text());

  const seen = new Set();
  const items = [];

  $('a[href^="/library/"]').each((_, el) => {
    if (items.length >= limit) return false; // break
    const href = $(el).attr('href');
    if (!href || seen.has(href)) return;
    seen.add(href);

    const name =
      $(el).find('h2, .name').first().text().trim() ||
      href.replace('/library/', '');
    const description = $(el).find('p, .description').first().text().trim();

    items.push({
      name,
      description,
      link: `https://ollama.com${href}`,
    });
  });

  return items;
}

function printModels(title, models) {
  console.log(`\n=== ${title} ===`);
  if (!models.length) return console.log('  (ничего не найдено)');
  for (const m of models) {
    console.log(`- ${m.name}${m.description ? ` — ${m.description}` : ''}`);
    console.log(`  ${m.link}`);
  }
}

async function main() {
  const results = await Promise.allSettled([
    getNewHFModels(),
    getNewOllamaModels(),
  ]);

  const labels = ['Свежие модели на Hugging Face', 'Новые модели в Ollama'];
  results.forEach((r, i) => {
    if (r.status === 'fulfilled') printModels(labels[i], r.value);
    else console.error(`Ошибка «${labels[i]}»:`, r.reason.message);
  });
}

main();

/*
=== Свежие модели на Hugging Face ===
- amoghshakya/gale — без тега
  https://huggingface.co/amoghshakya/gale
- terryyz/zz-whprobe2-90634 — без тега
  https://huggingface.co/terryyz/zz-whprobe2-90634
- MobiusDevelopment/FLUX.2-klein-4B-Q8_0 — text-to-image
  https://huggingface.co/MobiusDevelopment/FLUX.2-klein-4B-Q8_0
- terryyz/zz-whprobe-90634 — без тега
  https://huggingface.co/terryyz/zz-whprobe-90634
- KarlRobinson/syringe-ball-inflation — без тега
  https://huggingface.co/KarlRobinson/syringe-ball-inflation
- Tonic/halo-kernel-w-sft — без тега
  https://huggingface.co/Tonic/halo-kernel-w-sft
- upsilon011/Gemma — без тега
  https://huggingface.co/upsilon011/Gemma
- quoc-vuong/absa-semeval2014-models — без тега
  https://huggingface.co/quoc-vuong/absa-semeval2014-models
- oneiron-dev/Qwen3.8-27B-DFlash2-Kapitsa-GGUF — text-generation
  https://huggingface.co/oneiron-dev/Qwen3.8-27B-DFlash2-Kapitsa-GGUF
- AlignmentPersona/ap-qwen3-4b-rl-arm_6d5b70-s3 — без тега
  https://huggingface.co/AlignmentPersona/ap-qwen3-4b-rl-arm_6d5b70-s3
- dogknowsAI/59658281acb7fb6f — без тега
  https://huggingface.co/dogknowsAI/59658281acb7fb6f
- dogknowsAI/1a94e6470467da16 — без тега
  https://huggingface.co/dogknowsAI/1a94e6470467da16
- dogknowsAI/26ca1d741ed8a366 — без тега
  https://huggingface.co/dogknowsAI/26ca1d741ed8a366

=== Новые модели в Ollama ===
- llama3.1 — Llama 3.1 is a new state-of-the-art model from Meta available in 8B, 70B and 405B parameter sizes.
  https://ollama.com/library/llama3.1
- nomic-embed-text — A high-performing open embedding model with a large token context window.
  https://ollama.com/library/nomic-embed-text
- deepseek-r1 — DeepSeek-R1 is a family of open reasoning models with performance approaching that of leading models, such as O3 and Gemini 2.5 Pro.
  https://ollama.com/library/deepseek-r1
- llama3.2 — Meta's Llama 3.2 goes small with 1B and 3B models.
  https://ollama.com/library/llama3.2
- qwen2.5 — Qwen2.5 models are pretrained on Alibaba's latest large-scale dataset, encompassing up to 18 trillion tokens. The model supports up to 128K tokens and has multilingual support.
  https://ollama.com/library/qwen2.5
- qwen3 — Qwen3 is the latest generation of large language models in Qwen series, offering a comprehensive suite of dense and mixture-of-experts (MoE) models.
  https://ollama.com/library/qwen3
- gemma3 — The current, most capable model that runs on a single GPU.
  https://ollama.com/library/gemma3
- gemma2 — Google Gemma 2 is a high-performing and efficient model available in three sizes: 2B, 9B, and 27B.
  https://ollama.com/library/gemma2
- mistral — The 7B model released by Mistral AI, updated to version 0.3.
  https://ollama.com/library/mistral
- gemma4 — Gemma 4 models are designed to deliver frontier-level performance at each size. They are well-suited for reasoning, agentic workflows, coding, and multimodal understanding.
  https://ollama.com/library/gemma4
- qwen3.5 — Qwen 3.5 is a family of open-source multimodal models that delivers exceptional utility and performance.
  https://ollama.com/library/qwen3.5
- llama3 — Meta Llama 3: The most capable openly available LLM to date
  https://ollama.com/library/llama3
- qwen2.5-coder — The latest series of Code-Specific Qwen models, with significant improvements in code generation, code reasoning, and code fixing.
  https://ollama.com/library/qwen2.5-coder
*/