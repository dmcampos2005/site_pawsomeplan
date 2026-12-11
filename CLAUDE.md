# PawsomePlan — regras para escrever e publicar artigos

Site estático (pawsomeplan.com) gerado por `build.py` a partir de `src/`. Público: donos de cães nos EUA e no Canadá. Texto do site em inglês americano (um site só, `en-US`, sem hreflang); conversa com o Douglas em português.

## Escrever um artigo da fila

1. Pegue o primeiro item `pendente` de `CONTENT-QUEUE.md`. Antes de escrever, leia 2 ou 3 guias de `src/content/` para copiar o tom, a estrutura e o formato.
2. Pesquise o tema na web (WebSearch/WebFetch) e use **somente fontes confiáveis**: escolas de veterinária (Cornell, UC Davis, Penn Vet, Tufts, OVC/Guelph), AVMA, AAHA, ACVB, ASPCA, Humane World for Animals (ex-HSUS), CVMA (Canadian Veterinary Medical Association), BC SPCA, Ontario SPCA, sociedades protetoras locais, AKC, VCA, PetMD e estudos revisados por pares. Quando houver boa fonte canadense sobre o tema, cite pelo menos uma. Medidas sempre nos dois sistemas (ex.: 20 lb (9 kg), 70 °F (21 °C)). Cada afirmação importante precisa de uma fonte linkada no texto. Nunca invente números, estudos, citações ou credenciais.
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
8. Capa, imagem e vídeo: todo artigo novo leva **capa, pelo menos uma imagem no corpo e um vídeo**.
   - Capa: o `build.py` desenha sozinho (via `covers.py`) quando ela ainda não existe: `src/static/assets/img/covers/<slug>-<hash>` em WebP (640 e 1200) e JPG com título (redes sociais), mais 3 JPG **sem texto** (`-16x9`, `-4x3`, `-1x1`) usados em og:image, twitter:image e no schema Article (Google Discover pede imagem sem texto, 16:9, ≥ 1200 px). O `feed.xml` (RSS) é gerado sozinho a partir dos guias. **Foto real (Douglas, 11/12):** cada guia tem uma foto da Unsplash (só licença gratuita, nunca Unsplash+) em `src/photos.json` (id da página, id do CDN `photo-...`, autor, usuário, alt em inglês, foco do recorte). O `photos.py` baixa e recorta só quando falta (precisa de acesso a images.unsplash.com e Pillow); a foto vira a imagem do topo, a miniatura das listas, o og:image e a imagem do schema, com crédito "Photo: autor on Unsplash". Guia sem foto usa a capa desenhada. Ao criar guia novo, escolha a foto e confira o recorte. Precisa de `pip install pillow fonttools brotli --break-system-packages` só nesse caso. Opcionais no front matter: `cover_title: linha 1 / linha 2` (quando o título automático ficar ruim), `cover_label` e `cover_icon` (potty, crate, barking, aggression, puppy, anxiety, training, ladder, face, clipboard, chart). Commite os arquivos novos da capa.
   - Imagem: um gráfico ou diagrama original em SVG que explique um ponto do texto (dados com fonte, passos, escala, linha do tempo). Crie uma função `fig_<nome>()` em `build.py` no mesmo estilo das existentes (usa `svg_wrap`, cores `#cfe3d8`, `#eef4b9`, `#f2d4c3`, `#8a3b12`, `#1e2a33`), registre em `FIGURES` e use `{{figure:<nome>|<alt descritivo>|<legenda>}}` no texto. Números na imagem precisam vir das fontes do artigo. Não use fotos da web nem imagens de terceiros.
   - Vídeo: `{{video:<ID do YouTube>|<título exato do vídeo>}}`, perto da seção que ele ilustra. Só canais confiáveis (escolas de veterinária, AVMA, ASPCA, AKC, revistas científicas, veterinários ou adestradores certificados que usam reforço positivo). Confirme que o vídeo existe, o título e o canal pelo oEmbed (`https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v=<ID>&format=json`) e não use vídeos que mostrem enforcador, choque, punição ou intimidação.
   - Dados do vídeo para o Google: acrescente o ID em `src/videos.json` no mesmo formato das outras entradas (`title` exato, `channel`, `uploaded` com fuso, ex. `2019-10-11T07:35:00-07:00`, `seconds`, `description` = uma frase nossa e factual). Data e duração só da página real do vídeo: no navegador do app, em `https://www.youtube.com/`, rode `fetch('/watch?v=<ID>').then(r=>r.text()).then(t=>[t.match(/itemprop="uploadDate" content="([^"]+)"/)?.[1], t.match(/"lengthSeconds":"(\d+)"/)?.[1]])`. Sem dados reais, não invente: deixe fora do `videos.json` (o build avisa e o guia sai sem VideoObject).
8b. **Web Story (Douglas, 11/12): todo artigo novo precisa ter Web Story.** O `build.py` gera sozinho, via `stories.py`, uma Web Story AMP em `/stories/<slug>/` para cada guia que tem foto em `src/photos.json` (sem foto o build avisa `WARNING: ... has no Web Story` e o guia fica sem story: corrija escolhendo a foto). A story usa só texto do próprio guia, no visual aprovado pelo Douglas (capa com a foto em tela cheia e zoom lento, títulos grandes com a última palavra em destaque, páginas escuras e claras alternadas, rodapé com a marca): capa com título e `card`, página "The short answer" com o `problem` entre aspas e a 1ª frase do `short`, página "Keep in mind" com o resto do `short`, a 1ª tabela do guia (1ª e última coluna, como lista) quando houver, até 3 perguntas do FAQ (só as primeiras frases) e a página final com link para o guia. Cada página fica com até ~275 caracteres. O pôster 3:4 (960x1280) e o fundo 9:16 saem da foto (`-3x4.jpg`, `-9x16.jpg`, gerados pelo `photos.py` só quando faltam; commite). A story entra no `sitemap.xml`, na página `/stories/` e ganha link no "Short answer" do guia. Por isso: escreva o `short` em frases completas e curtas, comece cada resposta do FAQ com uma frase que se sustente sozinha e faça a 1ª tabela com a 1ª coluna curta. Não publique nome do adestrador revisor na story.
9. Negrito dentro de HTML cru (`<p class="note">`) usa `<strong>`, não `**`.
10. Palavra-chave: escreva para a palavra-chave de cauda longa da fila e responda a pergunta dela logo no `short` e no primeiro parágrafo; use as variações da coluna UB em subtítulos `##`/`###` ou no FAQ quando fizer sentido, sem repetir à força.
11. Item 25 (puppy crying in crate at night): ao publicar, reduza a seção `## Crying at night` de `crate-training-a-puppy.md` a 2–3 frases com link para o guia novo (evita canibalizar) e atualize o `updated` dele.
12. Escreva como um editor humano: frases variadas, exemplos concretos, nada de "In today's world", "delve", "furthermore", listas de três forçadas ou frases de efeito no fim dos parágrafos.

## Conferir e publicar

1. `pip install markdown --break-system-packages` (se faltar) e `python3 build.py`. O build tem que terminar sem erro.
2. Confira: o novo arquivo existe em `public/guides/<slug>/index.html`, a capa aparece no topo (abra `src/static/assets/img/covers/<slug>-*-640.webp` e veja se o título não ficou cortado), a figura existe em `public/assets/img/<nome>.svg` e a página tem o bloco de vídeo (e o `VideoObject` no JSON-LD), o título SEO tem ≤ 60 caracteres, a descrição 120–160, todos os links internos começam com uma página que existe em `public/`.
   Confira também `public/stories/<slug>/index.html` (a story do artigo novo) e, depois do deploy, valide no AMP: abra `https://pawsomeplan.com/stories/<slug>/#development=1` no navegador do app e veja no console "AMP validation successful" (ou use https://search.google.com/test/amp).
   O `llms.txt` e o `sitemap.xml` são gerados pelo build a partir dos guias (o guia novo entra sozinho; o `lastmod` vem do `updated` do front matter). Ao revisar um guia publicado, atualize o `updated`.
3. Atualize a linha do item em `CONTENT-QUEUE.md` para `publicado AAAA-MM-DD (<slug>)`.
4. `git add -A && git commit` com mensagem `Artigo: <título>` e `git push origin main`. A Cloudflare publica sozinha a partir do GitHub.

## Não fazer

- Não altere `stories.py` nem a regra `/stories/*` do `_headers` (CSP do AMP) sem pedido do Douglas.
- Não altere `build.py` (exceto para adicionar a figura SVG do artigo, item 8) nem `covers.py`, o CSS, os cabeçalhos de segurança, as páginas institucionais nem artigos já publicados, a não ser que o Douglas peça.
- Não publique dois artigos sobre a mesma intenção de busca de um guia existente; se o item da fila canibalizar um guia, escreva o ângulo diferente que está no tema (pt) e linke o guia existente.
