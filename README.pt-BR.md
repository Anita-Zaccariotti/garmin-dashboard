# Painel Garmin

[English](README.md) · **Português** · [Español](README.es.md)

Baixe os seus próprios dados do Garmin Connect para o seu computador e explore tudo num painel visual: sono, recuperação, corrida, um resumo do ano, padrões encontrados no seu histórico e (se quiser) como o ciclo menstrual afeta os seus treinos.

Tudo roda no seu computador. Os seus dados nunca são enviados para lugar nenhum.

![Visão Resumo, feita com dados simulados](docs/screenshots/summary.png)

> As imagens usam **dados simulados** (`--demo`), não os de uma pessoa real.

## O que você ganha

| Visão | O que mostra |
|---|---|
| **Resumo** | Sono, HRV, FC em repouso, passos e treinos dos últimos 7, 30, 90 ou 365 dias, com uma leitura escrita do período. |
| **Descobertas** | Padrões no histórico todo: eficiência na corrida, VO2 máx, recordes de 5 km, zonas de FC, piores noites da semana, treino à noite e sono, constância, melhor horário para correr. |
| **Corrida** | Recordes, quilômetros por mês, ritmo, eficiência (metros por batimento), zonas de FC e cadência. |
| **Seu ano** | Melhores meses, tabela mês a mês, marcos e carga de treino semanal. |
| **Ciclo** | Como energia, HRV, sono e treinos mudam antes e durante a menstruação, com os dados de ciclo do Garmin Connect. Só aparece com `sex` igual a `female`. |

Passe o mouse em qualquer gráfico para ver os detalhes. Cada gráfico explica como ler.

## Antes de começar

- **Python 3.10 ou mais novo.** Confira com `python3 --version`. Se precisar, baixe em [python.org](https://www.python.org/downloads/).
- **Uma conta Garmin Connect** com um relógio sincronizando nela.

> **Por que não a API oficial da Garmin?** O [Garmin Connect Developer Program](https://developer.garmin.com/gc-developer-program/) é só para empresas aprovadas. Este projeto usa a [`garminconnect`](https://github.com/cyberjunky/python-garminconnect), uma biblioteca não oficial que entra com a sua própria conta, do mesmo jeito que o site do Garmin Connect. Não tem ligação nem aval da Garmin, e pode parar de funcionar se a Garmin mudar o site.

## Passo a passo

### 1. Baixe o projeto e instale

```bash
git clone https://github.com/Anita-Zaccariotti/garmin-dashboard.git
cd garmin-dashboard
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

No Windows, use `.venv\Scripts\pip` e `.venv\Scripts\python` no lugar de `.venv/bin/...` em todos os comandos.

### 2. Teste com dados simulados (opcional)

```bash
.venv/bin/python build_dashboard.py --demo --lang pt-BR
```

Cria o `dashboard-demo.html` com um ano de dados inventados e abre no navegador. Não precisa de conta Garmin.

### 3. Baixe os seus dados

```bash
.venv/bin/python sync.py --days 365
```

- Na primeira vez, ele pede o **e-mail**, a **senha** e, se você usa verificação em duas etapas, o **código** do Garmin Connect. A senha é digitada no terminal e nunca é salva: só um token de sessão fica guardado, em `~/.garminconnect` no seu computador.
- Ele baixa, dia a dia: resumo diário (passos, frequência cardíaca, estresse, Body Battery), sono, HRV, atividades e, se você usa o acompanhamento de ciclo no Garmin Connect, as datas da menstruação.
- Um ano inteiro leva alguns minutos. O script espera um pouco entre os pedidos para a Garmin não bloquear.
- Tudo fica salvo no `garmin.db`, um arquivo SQLite nesta pasta.
- No final, ele gera o painel e abre.

Nas próximas vezes, rode sem `--days`. Ele continua do último dia baixado:

```bash
.venv/bin/python sync.py
```

### 4. Abra o painel

A sincronização já abre. Para gerar de novo sem baixar nada:

```bash
.venv/bin/python build_dashboard.py
```

Cria o `dashboard.html`, um arquivo único que abre em qualquer navegador, até sem internet (só as fontes vêm da internet).

## Personalize

Copie o `config.example.json` para `config.json` e edite:

```bash
cp config.example.json config.json
```

| Opção | Valores | O que faz |
|---|---|---|
| `language` | `en`, `pt-BR`, `es` | Idioma do painel. |
| `sex` | `female`, `male` | `female` mostra a visão Ciclo e baixa os dados de ciclo. `male` esconde, não baixa e usa o masculino em português e espanhol. |
| `cycle_view` | `true`, `false` | Desliga a visão Ciclo mesmo com `female`. |
| `cycle_note` | `regular`, `irregular` | `irregular` (por exemplo com DIU ou outro contraceptivo) muda como a visão Ciclo explica a análise. |
| `theme` | `matcha`, `ocean`, `graphite`, `mono`, `night` | Tema de cores. `mono` é preto, branco e cinza; `night` é escuro. |
| `colors` | `{"primary": "#2F6F4F", ...}` | Troca qualquer cor do tema. |
| `fonts` | `{"display": "Fraunces", "body": "DM Sans"}` | Qualquer família do [Google Fonts](https://fonts.google.com). |
| `views` | `["summary", "discoveries", "running", "year", "cycle"]` | Quais visões aparecem e em que ordem. A primeira abre por padrão. |
| `default_period` | `7`, `30`, `90`, `365` | Período selecionado ao abrir o Resumo. |
| `title` | texto ou `null` | Um título seu para a barra lateral. |

Também dá para testar opções numa única geração, sem mexer no arquivo:

```bash
.venv/bin/python build_dashboard.py --lang pt-BR --theme night
```

### A visão do ciclo menstrual

A visão Ciclo usa as datas de menstruação que você registra no **app Garmin Connect** (acompanhamento do ciclo, em Saúde feminina). O `sync.py` baixa essas datas junto com o resto dos dados. São necessárias pelo menos 3 menstruações.

Cada menstruação é alinhada pelo primeiro dia. A visão compara os 5 dias antes, os dias de fluxo leve (primeiro e últimos) e os de fluxo intenso (os do meio) com o resto do mês.

## Analise os dados por conta própria

Tudo fica no `garmin.db` (SQLite). Abra o `notebooks/analysis.ipynb` no Jupyter ou no VS Code para ver exemplos prontos com pandas:

```bash
.venv/bin/jupyter lab notebooks/analysis.ipynb
```

As tabelas estão descritas no [README em inglês](README.md#analyze-the-data-yourself).

## Como alguns números são calculados

- **Dias sem o relógio.** Um dia com menos de 12 horas medidas conta como "sem relógio" e fica fora da média de passos. Esses dias aparecem em cinza no calendário.
- **Eficiência na corrida** = velocidade ÷ frequência cardíaca, em metros por batimento, só corridas ao ar livre. Sobe quando o mesmo esforço te leva mais longe.
- **Meses incompletos** (o primeiro mês da sincronização e o mês atual) ficam marcados com `*`, e os totais deles não são comparados com meses completos.
- **Descobertas** são associações nos seus próprios dados, não orientação médica. Cada cartão diz quantos dias ou atividades sustentam a conclusão.

## Problemas comuns

- **"Login failed" ou "429 Too Many Requests".** A Garmin limita os logins. Espere uma hora e tente de novo. Se continuar, apague a pasta `~/.garminconnect` e entre de novo.
- **O download é lento.** É normal: um pedido por dia e por tipo de dado, com uma pausa curta entre eles.
- **Alguns gráficos estão vazios.** O seu relógio pode não medir aquilo (por exemplo HRV ou Body Battery em modelos mais antigos).

## Licença

[MIT](LICENSE). Garmin, Garmin Connect e Body Battery são marcas da Garmin Ltd. Este projeto não tem ligação com a Garmin.
