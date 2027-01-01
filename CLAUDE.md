# Onde Passa

App web pessoal: lê as listas do Simkl e mostra em qual streaming do Brasil cada filme ou série está. Interface e mensagens em português do Brasil. Uso principal no celular (Android).

## Estado atual
- Tudo em `index.html`: HTML, CSS e JavaScript puros, sem servidor, build ou dependências.
- Testado só com APIs simuladas. **Ainda não testado com contas reais do Simkl e do TMDB**: essa é a primeira tarefa.
- Hospedagem ainda não escolhida (opções: subdomínio separado na VM do Google Cloud ou GitHub Pages). Precisa de https.

## Rodar e testar
- Local: `python3 -m http.server 8000` e abrir http://localhost:8000
- Testes: `pip install playwright`, ter o Google Chrome instalado e rodar `python3 tests/test_app.py` (termina em `OK`; telas em `tests/telas/`)

## Regras
- Nunca colocar chaves ou tokens no código, nos testes ou no git. O usuário digita as chaves no app; elas ficam no localStorage do navegador.
- Mostrar só assinatura, grátis ou com anúncios. Sem aluguel nem compra.
- Textos vindos das APIs passam por `esc()` antes de virar HTML.
- Manter os créditos a Simkl, JustWatch e TMDB no rodapé e o link de cada título para o Simkl.

## Simkl (docs: https://api.simkl.org/llms.txt)
- Usar AUTH V2, fluxo de dispositivo: `POST /oauth2/device` e `/oauth2/token`. A V1 deve parar por volta de abril de 2027.
- Token de acesso dura 7 dias; o de renovação, 180 dias, contados de novo a cada uso. Renovar invalida o token anterior, por isso `refresh()` roda uma vez só por vez.
- Sempre chamar `/sync/activities` antes de ler listas. Só baixar o que mudou, com `date_from` igual ao `all` salvo. Consultar `/sync/all-items` em intervalos, sem essa checagem, pode suspender o client_id.
- Remoções não aparecem em `date_from`: quando `removed_from_list` muda, o app relê tudo.
- Primeira leitura: shows, movies e anime em sequência, nunca em paralelo.
- Limites: 10 GET/s e 1 POST/s. `client_id`, `app-name` e `app-version` vão em toda chamada.
- Anime é gravado dentro de `shows` em `/sync/history`, com temporada 1 (numeração AniDB).

## TMDB
- Streaming: `watch/providers`, região `BR`, dados do JustWatch. Crédito obrigatório.
- Em séries em andamento, consulta a temporada do próximo episódio e, se não houver dado, usa o da série.
- Cache de 1 dia por título; 7 dias se o título não foi encontrado.
- Uso comercial exige contrato com o TMDB. No Simkl, licença paga a partir de US$ 150/mês de receita.

## Próximos passos possíveis
1. Testar com as contas reais e corrigir diferenças no formato das respostas.
2. Publicar em https.
3. Instalação na tela inicial (manifest e service worker).
4. Aviso quando um título de "Quero ver" entrar em um streaming (exige servidor ou tarefa agendada).
