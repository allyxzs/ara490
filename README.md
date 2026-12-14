<p align="center"><img src="assets/logo.svg" width="110" alt="Logo do ARA 490 Roteiro: mapa dobrado com rota vermelha e alfinetes"></p>

# ARA 490 Roteiro

![Demonstração do Roteiro riscando a rota no mapa dobrado](assets/demo.gif)

> **Dobre o mapa, não o orçamento.**

Planejador de roteiro de viagem **100% local e privado**, em português e em
Python (só biblioteca padrão). Você informa as paradas com as coordenadas,
e o Roteiro estima as distâncias em linha reta, distribui as paradas por
dias, soma o orçamento por categoria e acompanha o checklist de viagem —
tudo como um mapa rodoviário dobrável aberto sobre a mesa: papel com
vincos, rota riscada à caneta vermelha, alfinetes numerados e anotações
nas margens. Sem rede, sem geocodificação externa, sem mandar nada para a
nuvem.

![Mapa dobrável do roteiro de demonstração](assets/print.png)

## O que ele faz

- **Paradas com coordenadas suas** — nome, latitude, longitude, dia e
  anotação. Nada é buscado em serviço externo: se você não informou, ele
  não inventa.
- **Distâncias estimadas em linha reta** pela fórmula de haversine
  (raio terrestre de 6.371,0088 km), rotuladas como estimativa em toda
  saída — **não são distâncias de estrada**.
- **Rumo inicial** de cada trecho, em graus e ponto cardeal
  (N, NE, L, SE, S, SO, O, NO), e horas estimadas a uma velocidade média
  configurável (padrão: 70 km/h).
- **Distribuição por dias** — paradas de cada dia e quilômetros de
  chegada (o trecho conta no dia em que você chega à parada).
- **Orçamento por categoria** — total, percentual de cada categoria,
  custo por dia e maior categoria. Categorias repetidas somam.
- **Checklist de viagem** — feitos, pendentes e percentual.
- **Anotações na margem** (alertas): trecho acima de 600 km em linha
  reta, dia sem paradas, dia com 4+ paradas, coordenadas repetidas e
  orçamento vazio.

## Demonstração (valores conferidos)

`./bin/ara490 demo` roda o roteiro Estrada Real — Belo Horizonte →
Ouro Preto → Mariana → Congonhas → São João del-Rei → Tiradentes, em
4 dias. Saída real (trechos):

```text
TRECHOS (linha reta, haversine)
  Belo Horizonte → Ouro Preto: 68,87 km, rumo 139,3° SE, ~0,98 h (chega no dia 1)
  Ouro Preto → Mariana: 9,07 km, rumo 85,1° L, ~0,13 h (chega no dia 2)
  Mariana → Congonhas: 48,06 km, rumo 253,3° O, ~0,69 h (chega no dia 3)
  Congonhas → São João del-Rei: 81,96 km, rumo 210,6° SO, ~1,17 h (chega no dia 3)
  São João del-Rei → Tiradentes: 9,47 km, rumo 73,1° L, ~0,14 h (chega no dia 4)
  TOTAL: 217,43 km em linha reta, ~3,11 h de deslocamento estimado
  Maior trecho: Congonhas → São João del-Rei (81,96 km); média de 43,49 km por trecho

DISTRIBUIÇÃO POR DIAS (4 dia(s))
  Dia 1: Belo Horizonte, Ouro Preto — 68,87 km de chegada
  Dia 2: Mariana — 9,07 km de chegada
  Dia 3: Congonhas, São João del-Rei — 130,02 km de chegada
  Dia 4: Tiradentes — 9,47 km de chegada

ORÇAMENTO POR CATEGORIA
  hospedagem          R$ 960,00  (34,3%)
  alimentação         R$ 720,00  (25,7%)
  transporte          R$ 540,00  (19,3%)
  passeios            R$ 380,00  (13,6%)
  imprevistos         R$ 200,00  (7,1%)
  TOTAL             R$ 2.800,00  (R$ 700,00 por dia)

CHECKLIST DE VIAGEM — 5/8 (62,5%)
```

![Gráfico SVG da rota e do orçamento](assets/grafico.svg)

O gráfico acima (`assets/grafico.svg`) é gerado pelo próprio código e
conferido byte a byte nos testes e no CI.

## Como rodar

Requer apenas Python 3.10+ (biblioteca padrão). Sem instalar nada:

```bash
./bin/ara490 demo                          # roteiro de demonstração
./bin/ara490 analise exemplo/estrada-real.json
./bin/ara490 grafico                       # regenera assets/grafico.svg
./bin/ara490 serve                         # mapa web em 127.0.0.1:4900
./bin/ara490 help
```

Ou pelos atalhos do `Makefile`: `make demo`, `make serve`, `make test`,
`make grafico`, `make check` (testes + demo + gráfico byte a byte).

## Formato do roteiro (JSON)

```json
{
  "titulo": "Estrada Real — de Belo Horizonte a Tiradentes",
  "velocidade_kmh": 70,
  "paradas": [
    {"nome": "Belo Horizonte", "lat": -19.9167, "lon": -43.9345,
     "dia": 1, "notas": "saída cedo, tanque cheio"},
    {"nome": "Ouro Preto", "lat": -20.3856, "lon": -43.5035, "dia": 1}
  ],
  "orcamento": [
    {"categoria": "hospedagem", "valor": 960},
    {"categoria": "alimentação", "valor": 720}
  ],
  "checklist": [
    {"item": "documentos e CNH", "feito": true},
    "lanche de estrada"
  ]
}
```

Regras: `lat` entre −90 e 90, `lon` entre −180 e 180, `dia` inteiro de
1 a 365, valores de orçamento não negativos, até 200 paradas. Item de
checklist pode ser só um texto (conta como pendente). O arquivo completo
da demonstração está em `exemplo/estrada-real.json`.

## Web e API

`./bin/ara490 serve` abre o mapa dobrável **só em `127.0.0.1:4900`**
(nada de fontes ou CDN externos; funciona offline). Na página dá para
marcar o checklist e espetar um alfinete novo pelo formulário da margem —
a rota é recalculada pela API local.

| Método e rota       | O que faz                                             |
|---------------------|-------------------------------------------------------|
| `GET /`             | o mapa rodoviário dobrável                            |
| `GET /api/saude`    | `{"ok": true, "agente": "ara490", ...}`               |
| `GET /api/demo`     | análise do roteiro de demonstração em JSON            |
| `POST /api/analise` | recebe um roteiro em JSON e devolve a análise         |

Respostas: `200` sucesso, `400` JSON/roteiro inválido (com `{"erro": ...}`
em português), `404` rota desconhecida, `405` método não permitido.

```bash
curl -s http://127.0.0.1:4900/api/demo
curl -s -X POST http://127.0.0.1:4900/api/analise \
  -H 'Content-Type: application/json' \
  --data @exemplo/estrada-real.json
```

## Testes

```bash
make test
```

42 testes (unittest, só stdlib): haversine e rumos conhecidos
(1° de latitude = 111,195 km), valores-âncora da demo
(217,43 km, R$ 2.800,00, R$ 700,00/dia, checklist 5/8 = 62,5%),
validação de coordenadas/dias/valores, alertas, gráfico SVG byte a byte,
CLI e servidor HTTP real em porta efêmera (200/400/404/405). A demo é
determinística e não depende de git, relógio nem rede — roda igual dentro
de um clone limpo.

Os assets visuais (`assets/print.png` e `assets/demo.gif`, 820×460) são
gerados da saída real da demo por `tools/make_assets.py` (usa Pillow só
para gerar os assets; a ferramenta em si não precisa dele):

```bash
make assets
```

## Estrutura

```text
ara490/
├── bin/ara490                  lançador (sem instalar nada)
├── src/roteiro/
│   ├── core.py                 haversine, rumo, validação, análise, demo
│   ├── report.py               relatório em texto (anotação na margem)
│   ├── grafico.py              mapa SVG determinístico + orçamento
│   ├── web.py                  o mapa rodoviário dobrável (HTML/CSS/JS)
│   ├── server.py               servidor 127.0.0.1:4900 e API JSON
│   └── cli.py                  demo · analise · grafico · serve · help
├── exemplo/estrada-real.json   o roteiro da demonstração
├── tests/test_roteiro.py       42 testes
├── tools/make_assets.py        gera print.png e demo.gif com PIL
├── assets/                     logo.svg · demo.gif · print.png · grafico.svg
├── Makefile · CHANGELOG.md · LICENSE (MIT)
└── .github/workflows/ci.yml    ubuntu-24.04, testes + gráfico byte a byte
```

## Limitações honestas

- **Linha reta não é estrada.** A distância real de rodovia costuma ser
  bem maior que a haversine entre os centros das cidades; use como ordem
  de grandeza para planejar, e confira o trajeto de verdade antes de sair.
- **Coordenadas são suas.** Sem geocodificação externa, um erro de
  digitação na latitude vira um alfinete no oceano — os alertas ajudam,
  mas não conferem o mapa por você.
- **O mapa é um esquema**, com projeção equirretangular simples e sem
  escala cartográfica; serve para enxergar ordem e direção das paradas.
- **Tempo estimado** usa uma velocidade média constante; não considera
  trânsito, serra, paradas para café nem pedágio.
- **Orçamento em reais, sem conversão** nem previsão de preços: os
  valores são os que você informar.
- **A página web não salva** o roteiro editado no formulário; para
  guardar, mantenha o arquivo JSON e use `analise` ou a API.

## Privacidade

Tudo roda na sua máquina: o servidor escuta apenas em `127.0.0.1:4900`,
a página não carrega nenhum recurso externo e nenhum dado de viagem sai
do computador. Não há conta, telemetria nem nuvem.

## Licença

MIT © 2026 allyxzs — veja [LICENSE](LICENSE).
