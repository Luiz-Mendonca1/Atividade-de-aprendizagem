# Quiz da escola

Aplicação web de quiz feita com Python, Flask e SQLite. Os alunos respondem a
questões de múltipla escolha e recebem a correção; o professor acompanha as
tentativas e a média da turma em `/professor`.

## Requisitos

- Python 3.9 ou superior
- Flask (instalado pelo `requirements.txt`)
- SQLite, incluído na biblioteca padrão do Python

## Executar no Windows

No PowerShell, a partir da pasta do projeto:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

Abra `http://127.0.0.1:5000` no navegador. Para parar o servidor, pressione
`Ctrl+C` no terminal. O banco é criado em `instance/quiz.sqlite3` na primeira
execução e as tentativas permanecem salvas entre reinicializações.

Para configurar uma chave de sessão própria, defina `QUIZ_SECRET_KEY` no
ambiente antes de iniciar. `QUIZ_DATABASE` pode apontar para outro arquivo
SQLite. O modo de depuração fica desligado por padrão; para ativá-lo apenas
durante o desenvolvimento, defina `FLASK_DEBUG=1`.

## Organização

- `app.py`: rotas HTTP, sessão do aluno e ligação entre as páginas e os dados.
- `repository.py`: consultas, gravação e cálculo de resultados.
- `database.py` e `schema.sql`: conexão, estrutura e dados iniciais do banco.
- `templates/`: páginas HTML renderizadas pelo Flask.
- `static/`: CSS e JavaScript básicos executados no navegador.
- `gifs/`: animações de feedback exibidas conforme a pontuação do aluno.
- `tests/`: testes do fluxo de resposta, validação e painel.

## Execução e ambiente

Não há etapa de build: o Python executa a aplicação e o Flask serve as páginas
e os arquivos estáticos. O navegador (sandbox do cliente) exibe a interface e
executa o JavaScript; ele não acessa diretamente o arquivo SQLite. O servidor
local Flask recebe as requisições e é o único componente que lê e grava o
banco. Mantenha o terminal do servidor aberto enquanto usa o quiz.

Este projeto é uma demonstração para execução local. O painel do professor não
tem autenticação; não o publique numa rede ou na internet sem implementar
controle de acesso e configuração de produção.

## Testes

```powershell
python -m unittest discover -s tests
```
