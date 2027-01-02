# Onde Passa

App web pessoal: lê as listas do Simkl e mostra em qual streaming do Brasil cada filme ou série está. Interface e mensagens em português do Brasil. Uso principal no celular (Android).

## Estado atual
- Tudo em `index.html`: HTML, CSS e JavaScript puros, sem servidor, build ou dependências. A fonte fica em `fonts/` (licença OFL).
- Publicado pelo GitHub Pages a partir da `main`: https://jdeiro-ui.github.io/ondepassa/. Todo push na `main` atualiza o site.
- Login e leitura da lista já funcionaram com contas reais. Gravações (visto, nota, adicionar, retirar) só foram testadas com APIs simuladas.

## Telas
- Três áreas na barra de baixo: Séries (Para ver, Em progresso, Agenda, Em dia, Em alta, Quero começar, Em pausa), Filmes (Disponíveis agora, Em progresso, Em alta, Sem streaming, Já vi) e Já vi. O botão voltar leva a Séries. Animes ficam em Séries, com filtro; filme de anime (`film`) fica em Filmes.
- "Por serviço" é a "carteira", um cartão por serviço; "Lista"/"Por episódio" mostra o serviço por extenso em cada linha.
- Em alta: até 100 títulos do ranking semanal do TMDB (mundial, não há ranking por país), guardados por 12 horas, com os filtros de ano de lançamento, "Nos meus serviços" e "Novos para mim" (esconde qualquer título que já esteja no Simkl). Serviços só são consultados para o que passa nos filtros de ano e de novos.
- Não tenho interesse (`nope`): esconde das sugestões (Em alta e busca vazia), nunca da busca por nome; não grava nada no Simkl. Entre aparelhos, `mix()` junta e vale a escolha mais recente de cada título.
- Parecidos (`findSims`), só no Em alta: mesmo tipo e idioma e 2/3 dos gêneros em comum com 3 ou mais recusados, desde que sejam mais que os parecidos vistos ou desejados. Sempre mostrar quantos foram ocultos, o motivo e como reverter. `nope` com `on: 0` nunca é ocultado de novo. Gêneros ficam em `taste`, uma consulta ao TMDB por título.
- Já vi: `past` guarda o título completo de concluídos e abandonados; séries em andamento com episódio visto também entram. Títulos em português vêm de `pt`, só para o que está na tela.
- Episódios vistos (`eps`): só quando a pessoa toca no botão. Uma leitura completa por lista (`/sync/all-items/{tipo}/{status}` com `extended=full`), guardada, e depois só `date_from`. Nunca usar `/sync/watched`: proibido para apps que sincronizam a lista.
- Desmarcar: filme sai do histórico; série só perde o último episódio visto (`lw`). NUNCA enviar série a `/sync/history/remove` sem temporada e episódio: o Simkl apaga todo o histórico dela. A exceção é `drop()`, só para títulos nunca começados.
- Assistindo abre "Por episódio" (uma linha por série, com o serviço por extenso, `left()` e a data do último lançado); "Por serviço" é a carteira. "Para ver" e a ordem usam `up`, as datas de `/tv/episodes/{id}` e `/anime/episodes/{id}` do Simkl. Não usar o TMDB para isso (registra com atraso o que saiu hoje) nem as contagens do Simkl (ficam velhas).
- Agenda (`agenda`): próximos episódios por dia, de `up` (Simkl); sem data lá, usa `nx` do TMDB. De "Quero começar", só estreias de temporada.
- Em progresso (`halves`): junta `prog` (marcado com "Estou vendo", um toque, na conta, sem prazo; não perguntar nem mostrar onde parou, a pedido do usuário) com `plays`, as pausas de `/sync/playback` gravadas por players como o Nuvio (o Simkl as apaga em 7 dias no plano grátis). Só ler quando o `playback` de `/sync/activities` mudar; o app nunca grava pausas. Some ao marcar como visto. Em série ainda não começada, "Estou vendo" passa a série para `watching` sem marcar episódio.
- Em dia: séries em `watching` sem `next_to_watch`, em grade, ordenadas pela data do próximo episódio (`next_episode_to_air` do TMDB, campo `nx`).
- Tocar em um serviço abre o "baralho" (só os cartões próximos existem na página) ou a grade.
- No celular (até 600px), baralho e ficha ocupam a tela toda; só o pedido de nota (`open(html, true)`) é painel parcial.
- Tema: `op.theme` vazio acompanha o celular; `light`/`dark` valem só no aparelho. Cores sempre por `light-dark()`.
- Trailer (filmes): vídeo `official` do TMDB, com preferência por pt-BR; depois o do Simkl; por fim, busca no YouTube. O botão só diz "oficial" quando o TMDB confirma.
- Ficha: lista os próximos episódios, carregados ao abrir. Séries vêm do TMDB (`season/N`); animes, de `/anime/episodes/{id}` do Simkl, porque a numeração do TMDB difere.
- Título original sempre aparece sob o nome na ficha (`#orig`), mesmo quando é igual; em outro alfabeto, com o nome do Simkl entre parênteses.
- Elenco, direção/criação e ficha técnica: TMDB, ao abrir a ficha. Premiações: campo `Awards` do OMDb, traduzido por `prizes()`; formato desconhecido aparece no original.
- Se você gosta disso (`fillLike`): `recommendations` do TMDB, sem os recusados (`nope`); serviços consultados só quando a fileira aparece. `trail` guarda o caminho para voltar à ficha anterior.
- Notas na ficha: Simkl e IMDb (MyAnimeList quando falta IMDb) vêm do detalhe do Simkl (`ratings`). Rotten Tomatoes vem do OMDb, com chave opcional (`keys.omdb`); muitas séries não têm essa nota lá.
- Novidades: só títulos da lista do usuário. O app compara a consulta atual ao TMDB com a anterior do mesmo título; a data é a do dia em que o app percebeu. A primeira consulta nunca gera novidade.
- Busca: procura na lista e no TMDB; o + grava em "Quero ver" no Simkl.
- Marcar como visto: toda ficha tem "Já vi" (`bindAll`/`markAll`), mesmo fora da lista. Série inteira usa `/sync/history` com `status: completed` e sem episódios: marca os já lançados; em andamento, o Simkl deixa como `watching`. A pergunta "Quando você viu?" serve de confirmação; "Há mais tempo" grava `1970-01-01T00:00:01Z`, a marca oficial do Simkl para data desconhecida (mostrar "há muito tempo", nunca 1970). Depois vem a nota.
- Viu algo ontem? (`drawAsk`): uma vez por dia (vira às 5h), em Séries > Para ver; até vários episódios seguidos por série, gravados em um só `/sync/history` com `watched_at` de ontem às 20h. Só episódios que já tinham saído. Nota só ao terminar a temporada. `asked` também fica na conta, para não repetir em outro aparelho.
- Nota: pedida depois de cada "Já vi" e, ao sincronizar, para o que foi visto fora do app nos últimos 7 dias.
- As telas usam `history` para o botão voltar do Android funcionar.

## Instalação
- PWA: `manifest.webmanifest`, `icons/` e `sw.js`. O `sw.js` tenta a rede primeiro e só guarda arquivos deste site, nunca respostas das APIs. Mudou a lista `BASE`? Trocar o nome em `CACHE`.
- O convite para instalar usa `beforeinstallprompt`; não aparece na demonstração.

## Rodar e testar
- Local: `python3 -m http.server 8000` e abrir http://localhost:8000
- Testes: `pip install playwright`, ter o Google Chrome instalado e rodar `python3 tests/test_app.py` (termina em `OK`; telas em `tests/telas/`) e `python3 tests/test_pwa.py` (instalação e uso sem internet)

## Regras
- Nunca colocar chaves ou tokens do Simkl, do TMDB e do OMDb no código, nos testes ou no git. O usuário digita as chaves no app; elas ficam no localStorage e, com login Google, no Firestore da conta. A configuração `FB` (apiKey do Firebase) é pública por natureza e pode ficar no código.
- Mostrar só assinatura, grátis ou com anúncios. Sem aluguel nem compra.
- Textos vindos das APIs passam por `esc()` antes de virar HTML.
- Manter os créditos a Simkl, JustWatch, TMDB e OMDb no rodapé e o link de cada título para o Simkl.

## Simkl (docs: https://api.simkl.org/llms.txt)
- Usar AUTH V2, fluxo de dispositivo: `POST /oauth2/device` e `/oauth2/token`. A V1 deve parar por volta de abril de 2027.
- Token de acesso dura 7 dias; o de renovação, 180 dias, contados de novo a cada uso. Renovar invalida o token anterior, por isso `refresh()` roda uma vez só por vez.
- Sempre chamar `/sync/activities` antes de ler listas. Só baixar o que mudou, com `date_from` igual ao `all` salvo. Consultar `/sync/all-items` em intervalos, sem essa checagem, pode suspender o client_id.
- Remoções não aparecem em `date_from`: quando `removed_from_list` muda, o app relê tudo.
- Primeira leitura: shows, movies e anime em sequência, nunca em paralelo.
- Limites: 10 GET/s e 1 POST/s. `client_id`, `app-name` e `app-version` vão em toda chamada.
- Gravações respondem 201 mesmo sem reconhecer o título: sempre conferir `not_found` (função `write()`).
- Adicionar a "Quero ver" um título já concluído o tiraria dos concluídos. Por isso o app guarda os concluídos e abandonados em `past` e bloqueia.
- `/sync/history/remove` sem episódios apaga o título e o histórico: só usar em título de "Quero ver" nunca visto (`canDrop()`).
- Mudança só de nota não vem em `all-items`: quando `rated_at` muda, ler `/sync/ratings` com `date_from`.
- A nota (1 a 10) vale para o título inteiro, não por episódio.
- Mudou o formato dos dados salvos? Aumentar `DATA` para forçar uma leitura completa.
- Anime é gravado dentro de `shows` em `/sync/history`, com temporada 1 (numeração AniDB).

## Conta Google (Firebase, projeto ondepassa-adc89)
- Login opcional por popup (redirect não funciona com domínio diferente do authDomain). Só o SDK de Auth é carregado; o Firestore é usado por REST.
- `users/{uid}` guarda `keys`, `token`, `off`, `nope`, `asked` e `prog` como texto JSON. A regra do Firestore só permite a própria conta; não afrouxar.
- Mudou um desses campos? Chamar `push("campo")`. Sem rede, ele fica em `dirty` e sobe depois.
- Antes de renovar o token do Simkl, `refresh()` relê a conta: outro aparelho pode já ter renovado.
- "Sair deste aparelho" limpa só o navegador; "Desconectar do Simkl" vale para todos os aparelhos.

## TMDB
- Streaming: `watch/providers`, região `BR`, dados do JustWatch. Crédito obrigatório.
- Em séries em andamento, consulta a temporada do próximo episódio e, se não houver dado, usa o da série.
- Cache de 1 dia por título; 7 dias se o título não foi encontrado.
- Uso comercial exige contrato com o TMDB. No Simkl, licença paga a partir de US$ 150/mês de receita.

## Próximos passos possíveis
1. Conferir as gravações com a conta real.
2. Notificação no celular quando um título entrar em um streaming (exige servidor ou tarefa agendada).
