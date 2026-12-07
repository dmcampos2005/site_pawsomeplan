# PawsomePlan — regras para escrever e publicar artigos

Site estático (pawsomeplan.com) gerado por `build.py` a partir de `src/`. Público: donos de cães nos EUA. Texto do site em inglês americano; conversa com o Douglas em português.

## Escrever um artigo da fila

1. Pegue o primeiro item `pendente` de `CONTENT-QUEUE.md`. Antes de escrever, leia 2 ou 3 guias de `src/content/` para copiar o tom, a estrutura e o formato.
2. Pesquise o tema na web (WebSearch/WebFetch) e use **somente fontes confiáveis**: escolas de veterinária (Cornell, UC Davis, Penn Vet, Tufts), AVMA, AAHA, ACVB, ASPCA, Humane Society, sociedades protetoras locais, AKC, VCA, PetMD e estudos revisados por pares. Cada afirmação importante precisa de uma fonte linkada no texto. Nunca invente números, estudos, citações ou credenciais.
3. Crie `src/content/<slug>.md`. O slug é a palavra-chave em kebab-case, curta (ex.: `most-aggressive-dog-breeds`). Front matter obrigatório:

```
---
title: (título visível, frase em minúsculas exceto a 1ª palavra)
seo_title: (até 60 caracteres, termina com " | PawsomePlan")
description: (120–155 caracteres)
topic: (aggression | barking | puppy | potty | crate | anxiety | training)
order: (o número # da fila)
published: AAAA-MM-DD (data de hoje)
updated: AAAA-MM-DD (data de hoje)
problem: (frase do dono, em 1ª pessoa, ex.: "My dog chews everything")
card: (1 frase de resumo, até ~110 caracteres)
short: (resposta curta de 2–4 frases)
related: (2–3 slugs de guias já existentes, separados por vírgula)
---
```

4. Corpo: 900–1.400 palavras, só títulos `##` e `###` (o título principal vem do front matter). Abra com 1–2 parágrafos que respondem a dor do leitor. Estrutura útil: por que acontece → o que fazer hoje (passos) → plano de 1–4 semanas → o que não fazer → quando chamar veterinário/profissional. Obrigatório no fim: `## Frequently asked questions` (3–5 perguntas em `###`) e `## Sources` (lista com links).
5. Métodos sempre baseados em recompensa. Nunca recomende choque, enforcador, coleira de pinos, punição física ou intimidação. Em agressão, mordida ou problema de saúde, mande ao veterinário/profissional.
6. Links internos: pelo menos 2 links no texto para guias ou ferramentas existentes (`/guides/<slug>/`, `/tools/dog-age-calculator/`, `/tools/puppy-food-calculator/`, `/tools/puppy-socialization-checklist/`).
7. Afiliados: no máximo um bloco por artigo, só quando o curso combina com o problema: `{{affiliate:brain}}` (Brain Training for Dogs: obediência, comportamento, filhotes, ansiedade) ou `{{affiliate:quiz}}` (My Dog Plan Quiz: latido, plano geral). Nada de afiliado em artigos de saúde/alimentação ou de pergunta simples.
8. Imagem e vídeo: todo artigo novo leva **pelo menos uma imagem e um vídeo**.
   - Imagem: um gráfico ou diagrama original em SVG que explique um ponto do texto (dados com fonte, passos, escala, linha do tempo). Crie uma função `fig_<nome>()` em `build.py` no mesmo estilo das existentes (usa `svg_wrap`, cores `#cfe3d8`, `#eef4b9`, `#f2d4c3`, `#8a3b12`, `#1e2a33`), registre em `FIGURES` e use `{{figure:<nome>|<alt descritivo>|<legenda>}}` no texto. Números na imagem precisam vir das fontes do artigo. Não use fotos da web nem imagens de terceiros.
   - Vídeo: `{{video:<ID do YouTube>|<título exato do vídeo>}}`, perto da seção que ele ilustra. Só canais confiáveis (escolas de veterinária, AVMA, ASPCA, AKC, revistas científicas, veterinários ou adestradores certificados que usam reforço positivo). Confirme que o vídeo existe, o título e o canal pelo oEmbed (`https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v=<ID>&format=json`) e não use vídeos que mostrem enforcador, choque, punição ou intimidação.
9. Negrito dentro de HTML cru (`<p class="note">`) usa `<strong>`, não `**`.
10. Escreva como um editor humano: frases variadas, exemplos concretos, nada de "In today's world", "delve", "furthermore", listas de três forçadas ou frases de efeito no fim dos parágrafos.

## Conferir e publicar

1. `pip install markdown --break-system-packages` (se faltar) e `python3 build.py`. O build tem que terminar sem erro.
2. Confira: o novo arquivo existe em `public/guides/<slug>/index.html`, a figura existe em `public/assets/img/<nome>.svg` e a página tem o bloco de vídeo, o título SEO tem ≤ 60 caracteres, a descrição 120–160, todos os links internos começam com uma página que existe em `public/`.
3. Atualize a linha do item em `CONTENT-QUEUE.md` para `publicado AAAA-MM-DD (<slug>)`.
4. `git add -A && git commit` com mensagem `Artigo: <título>` e `git push origin main`. A Cloudflare publica sozinha a partir do GitHub.

## Não fazer

- Não altere `build.py` (exceto para adicionar a figura SVG do artigo, item 8), o CSS, os cabeçalhos de segurança, as páginas institucionais nem artigos já publicados, a não ser que o Douglas peça.
- Não publique dois artigos sobre a mesma intenção de busca de um guia existente; se o item da fila canibalizar um guia, escreva o ângulo diferente que está no tema (pt) e linke o guia existente.
