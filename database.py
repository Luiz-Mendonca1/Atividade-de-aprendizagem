
from contextlib import contextmanager
import sqlite3
from pathlib import Path


@contextmanager
def connect(database_path):
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    try:
        with connection:
            yield connection
    finally:
        connection.close()


# ==========================================================
# COMEÇO DA ALTERAÇÃO 1
# Migração do banco de dados existente.
# Adiciona matéria, dificuldade e tipo de quiz.
# ==========================================================

def _migrate_schema(connection):
    question_columns = {
        row["name"]
        for row in connection.execute(
            "PRAGMA table_info(questions)"
        ).fetchall()
    }

    if "subject" not in question_columns:
        connection.execute(
            "ALTER TABLE questions ADD COLUMN subject TEXT"
        )

    if "difficulty" not in question_columns:
        connection.execute(
            "ALTER TABLE questions ADD COLUMN difficulty TEXT"
        )

    submission_columns = {
        row["name"]
        for row in connection.execute(
            "PRAGMA table_info(submissions)"
        ).fetchall()
    }

    if "quiz_type" not in submission_columns:
        connection.execute(
            """
            ALTER TABLE submissions
            ADD COLUMN quiz_type TEXT NOT NULL DEFAULT 'tradicional'
            """
        )

    if "subject" not in submission_columns:
        connection.execute(
            "ALTER TABLE submissions ADD COLUMN subject TEXT"
        )

    if "difficulty" not in submission_columns:
        connection.execute(
            "ALTER TABLE submissions ADD COLUMN difficulty TEXT"
        )

# FIM DA ALTERAÇÃO 1
# ==========================================================


# ==========================================================
# COMEÇO DA ALTERAÇÃO 2
# Inicialização do banco e cadastro automático das perguntas.
# ==========================================================

def init_db(database_path):
    Path(database_path).parent.mkdir(parents=True, exist_ok=True)
    schema_path = Path(__file__).with_name("schema.sql")

    with connect(database_path) as connection:
        connection.executescript(
            schema_path.read_text(encoding="utf-8")
        )

        _migrate_schema(connection)
        _seed_questions(connection)
        _seed_personalized_questions(connection)

# FIM DA ALTERAÇÃO 2
# ==========================================================


# ==========================================================
# PERGUNTAS ORIGINAIS
# Mantidas para preservar o quiz tradicional dos colegas.
# ==========================================================

def _seed_questions(connection):
    questions = [
        (
            "Qual é o planeta conhecido como Planeta Vermelho?",
            ["Vênus", "Marte", "Júpiter", "Mercúrio"],
            1,
        ),
        (
            "Qual é o resultado de 7 × 8?",
            ["54", "56", "64", "48"],
            1,
        ),
        (
            "Qual destes animais é um mamífero?",
            ["Tubarão", "Sapo", "Golfinho", "Tartaruga"],
            2,
        ),
        (
            "Em qual estado físico a água normalmente se encontra a 100 °C, ao nível do mar?",
            ["Sólido", "Líquido", "Gasoso", "Plasma"],
            2,
        ),
        (
            "Qual é a principal estrela do nosso sistema solar?",
            ["Sirius", "Sol", "Lua", "Polaris"],
            1,
        ),
        (
            "Qual é o maior oceano do planeta Terra?",
            ["Oceano Atlântico", "Oceano Índico", "Oceano Pacífico", "Oceano Ártico"],
            2,
        ),
        (
            "Quantos lados tem um triângulo?",
            ["Dois", "Três", "Quatro", "Cinco"],
            1,
        ),
        (
            "Qual destes é um país da América do Sul?",
            ["Portugal", "Canadá", "Brasil", "Egito"],
            2,
        ),
        (
            "Qual instrumento mede a temperatura?",
            ["Termômetro", "Barômetro", "Velocímetro", "Bússola"],
            0,
        ),
        (
            "Quantos dias tem uma semana?",
            ["5", "6", "7", "8"],
            2,
        ),
    ]

    for prompt, choices, correct_index in questions:
        existing = connection.execute(
            "SELECT id FROM questions WHERE prompt = ?",
            (prompt,),
        ).fetchone()

        if existing:
            continue

        cursor = connection.execute(
            "INSERT INTO questions (prompt) VALUES (?)",
            (prompt,),
        )

        question_id = cursor.lastrowid

        connection.executemany(
            """
            INSERT INTO choices (question_id, text, is_correct)
            VALUES (?, ?, ?)
            """,
            [
                (question_id, choice, int(index == correct_index))
                for index, choice in enumerate(choices)
            ],
        )


# ==========================================================
# COMEÇO DA ALTERAÇÃO 3
# Cadastro das perguntas do quiz personalizado.
# Primeiro bloco: Matemática - Fácil.
# ==========================================================


# ==========================================================
# COMEÇO DA ALTERAÇÃO 3
# Banco completo do quiz personalizado.
# 5 matérias, 3 dificuldades e 10 perguntas por combinação.
# ==========================================================

def _seed_personalized_questions(connection):

    questions = [

        # --------------------------------------------------
        # MATEMÁTICA - FÁCIL
        # --------------------------------------------------

        ("Matemática", "Fácil", "Quanto é 25 + 17?",
         ["40", "42", "43", "45"], 1),

        ("Matemática", "Fácil", "Qual é o resultado de 6 × 7?",
         ["36", "40", "42", "48"], 2),

        ("Matemática", "Fácil", "Quanto é a metade de 30?",
         ["10", "12", "15", "18"], 2),

        ("Matemática", "Fácil", "Um quadrado possui lados de 5 cm. Qual é seu perímetro?",
         ["10 cm", "15 cm", "20 cm", "25 cm"], 2),

        ("Matemática", "Fácil", "Qual é o resultado de 0,5 + 0,25?",
         ["0,25", "0,50", "0,75", "1,00"], 2),

        ("Matemática", "Fácil", "Quanto é 90 - 37?",
         ["43", "53", "57", "63"], 1),

        ("Matemática", "Fácil", "Um triângulo possui lados de 3 cm, 4 cm e 5 cm. Qual é seu perímetro?",
         ["9 cm", "10 cm", "12 cm", "15 cm"], 2),

        ("Matemática", "Fácil", "Qual fração representa o mesmo valor que 2/4?",
         ["1/2", "1/3", "2/3", "3/4"], 0),

        ("Matemática", "Fácil", "Quantos minutos existem em 1 hora e 45 minutos?",
         ["95 minutos", "100 minutos", "105 minutos", "115 minutos"], 2),

        ("Matemática", "Fácil", "Um retângulo possui 8 cm de comprimento e 3 cm de largura. Qual é sua área?",
         ["11 cm²", "16 cm²", "24 cm²", "30 cm²"], 2),

        # --------------------------------------------------
        # MATEMÁTICA - MÉDIO
        # --------------------------------------------------

        ("Matemática", "Médio", "Resolva a equação: 3x + 5 = 20.",
         ["x = 4", "x = 5", "x = 6", "x = 7"], 1),

        ("Matemática", "Médio", "Quanto é 15% de 200?",
         ["20", "25", "30", "35"], 2),

        ("Matemática", "Médio", "Qual é o resultado de 2/3 + 1/6?",
         ["1/2", "2/3", "5/6", "1"], 2),

        ("Matemática", "Médio", "Um triângulo tem base de 10 cm e altura de 6 cm. Qual é sua área?",
         ["20 cm²", "25 cm²", "30 cm²", "60 cm²"], 2),

        ("Matemática", "Médio", "Quatro cadernos custam R$ 12,00 cada. Se alguém pagar R$ 60,00, qual será o troco?",
         ["R$ 8,00", "R$ 10,00", "R$ 12,00", "R$ 15,00"], 2),

        ("Matemática", "Médio", "Qual é o resultado de 2 elevado à quarta potência?",
         ["8", "12", "16", "24"], 2),

        ("Matemática", "Médio", "Qual é a média aritmética dos números 6, 8 e 10?",
         ["7", "8", "9", "10"], 1),

        ("Matemática", "Médio", "Um retângulo possui 9 cm de comprimento e 4 cm de largura. Qual é seu perímetro?",
         ["13 cm", "18 cm", "26 cm", "36 cm"], 2),

        ("Matemática", "Médio", "Uma receita utiliza ingredientes na proporção de 2 para 3. Se o total é de 25 porções, quantas correspondem à primeira parte?",
         ["5", "10", "15", "20"], 1),

        ("Matemática", "Médio", "Como podemos representar 0,75 em porcentagem?",
         ["7,5%", "25%", "75%", "750%"], 2),

        # --------------------------------------------------
        # MATEMÁTICA - DIFÍCIL
        # --------------------------------------------------

        ("Matemática", "Difícil", "Resolva: 2x - 7 = 15.",
         ["x = 9", "x = 10", "x = 11", "x = 12"], 2),

        ("Matemática", "Difícil", "Um produto custa R$ 250,00 e recebe desconto de 20%. Qual será o preço final?",
         ["R$ 180,00", "R$ 190,00", "R$ 200,00", "R$ 220,00"], 2),

        ("Matemática", "Difícil", "Qual é a área de um círculo com raio de 3 cm? Utilize π = 3,14.",
         ["18,84 cm²", "24,12 cm²", "28,26 cm²", "31,40 cm²"], 2),

        ("Matemática", "Difícil", "Qual é o resultado de 3/4 dividido por 1/2?",
         ["1/2", "1", "3/2", "2"], 2),

        ("Matemática", "Difícil", "Um capital de R$ 1.000,00 rende juros simples de 2% ao mês durante 3 meses. Qual é o valor dos juros?",
         ["R$ 40,00", "R$ 50,00", "R$ 60,00", "R$ 80,00"], 2),

        ("Matemática", "Difícil", "Em um sistema, x + y = 10 e x - y = 2. Qual é o valor de x?",
         ["4", "5", "6", "8"], 2),

        ("Matemática", "Difícil", "Um triângulo retângulo possui catetos de 6 cm e 8 cm. Qual é a hipotenusa?",
         ["9 cm", "10 cm", "12 cm", "14 cm"], 1),

        ("Matemática", "Difícil", "Cinco trabalhadores realizam um serviço em 12 dias. Mantendo o mesmo ritmo, quanto tempo dez trabalhadores levariam?",
         ["4 dias", "6 dias", "8 dias", "10 dias"], 1),

        ("Matemática", "Difícil", "Qual é o resultado de 2³ × 2²?",
         ["16", "24", "32", "64"], 2),

        ("Matemática", "Difícil", "Uma caixa contém 3 bolas vermelhas e 2 azuis. Retirando duas bolas sem reposição, qual é a probabilidade de ambas serem vermelhas?",
         ["1/5", "3/10", "1/2", "3/5"], 1),

        # --------------------------------------------------
        # GEOGRAFIA - FÁCIL
        # --------------------------------------------------

        ("Geografia", "Fácil", "Qual é a capital do Brasil?",
         ["Rio de Janeiro", "Brasília", "São Paulo", "Salvador"], 1),

        ("Geografia", "Fácil", "Qual é o terceiro planeta do Sistema Solar?",
         ["Mercúrio", "Vênus", "Terra", "Marte"], 2),

        ("Geografia", "Fácil", "Qual é o maior oceano do planeta?",
         ["Atlântico", "Índico", "Pacífico", "Ártico"], 2),

        ("Geografia", "Fácil", "Qual é a latitude da Linha do Equador?",
         ["0°", "23,5°", "45°", "90°"], 0),

        ("Geografia", "Fácil", "Qual representação mostra a superfície terrestre de forma reduzida?",
         ["Fotografia", "Mapa", "Gráfico", "Tabela"], 1),

        ("Geografia", "Fácil", "Em qual direção o Sol nasce, de maneira geral?",
         ["Norte", "Oeste", "Leste", "Sul"], 2),

        ("Geografia", "Fácil", "Qual bioma ocupa grande parte da região Norte do Brasil?",
         ["Amazônia", "Pampa", "Caatinga", "Pantanal"], 0),

        ("Geografia", "Fácil", "Como se chama o local onde um rio começa?",
         ["Foz", "Nascente", "Leito", "Afluente"], 1),

        ("Geografia", "Fácil", "Em qual continente está localizado o Brasil?",
         ["Europa", "Ásia", "América do Sul", "África"], 2),

        ("Geografia", "Fácil", "Qual oceano banha a costa brasileira?",
         ["Pacífico", "Atlântico", "Índico", "Ártico"], 1),

        # --------------------------------------------------
        # GEOGRAFIA - MÉDIO
        # --------------------------------------------------

        ("Geografia", "Médio", "Qual região brasileira possui a maior extensão territorial?",
         ["Sudeste", "Sul", "Norte", "Centro-Oeste"], 2),

        ("Geografia", "Médio", "Qual característica da vegetação da Caatinga ajuda as plantas a sobreviverem à seca?",
         ["Folhas sempre largas", "Adaptações à falta de água", "Dependência de neve", "Ausência total de raízes"], 1),

        ("Geografia", "Médio", "Qual é a maior bacia hidrográfica do Brasil em extensão?",
         ["Bacia Amazônica", "Bacia do Paraná", "Bacia do Uruguai", "Bacia do São Francisco"], 0),

        ("Geografia", "Médio", "O que geralmente acontece com a temperatura do ar quando a altitude aumenta?",
         ["Aumenta sempre", "Tende a diminuir", "Permanece sempre igual", "Passa a depender apenas da longitude"], 1),

        ("Geografia", "Médio", "O que significa urbanização?",
         ["Crescimento das áreas rurais", "Redução das cidades", "Aumento da população urbana", "Desaparecimento das metrópoles"], 2),

        ("Geografia", "Médio", "Qual característica é preservada localmente pela projeção de Mercator?",
         ["As áreas continentais em tamanho real", "Os ângulos", "As distâncias entre todos os pontos", "O formato exato de todos os oceanos"], 1),

        ("Geografia", "Médio", "Qual fator explica principalmente a existência dos fusos horários?",
         ["A diferença de longitude", "A altitude das montanhas", "A quantidade de oceanos", "A direção dos ventos"], 0),

        ("Geografia", "Médio", "O fenômeno El Niño está associado a qual alteração?",
         ["Resfriamento do Atlântico Norte", "Aumento das geleiras polares", "Aquecimento das águas do Pacífico equatorial", "Desaparecimento das correntes marítimas"], 2),

        ("Geografia", "Médio", "Como é chamado o deslocamento de pessoas do campo para as cidades?",
         ["Migração pendular", "Êxodo rural", "Transumância", "Imigração internacional"], 1),

        ("Geografia", "Médio", "Qual destas fontes de energia é renovável?",
         ["Carvão mineral", "Petróleo", "Energia solar", "Gás natural"], 2),

        # --------------------------------------------------
        # GEOGRAFIA - DIFÍCIL
        # --------------------------------------------------

        ("Geografia", "Difícil", "Em um mapa de escala 1:100.000, uma distância de 4,5 cm representa quantos quilômetros na realidade?",
         ["0,45 km", "4,5 km", "45 km", "450 km"], 1),

        ("Geografia", "Difícil", "A partir de qual referência são medidas as longitudes geográficas?",
         ["Linha do Equador", "Trópico de Capricórnio", "Meridiano de Greenwich", "Círculo Polar Ártico"], 2),

        ("Geografia", "Difícil", "Qual fator contribui diretamente para a formação de ilhas de calor urbanas?",
         ["Aumento da vegetação", "Concentração de asfalto e edifícios", "Redução de construções", "Maior presença de áreas florestais"], 1),

        ("Geografia", "Difícil", "Como ocorre a chuva orográfica?",
         ["O ar úmido sobe ao encontrar uma barreira de relevo", "O ar quente desaparece no oceano", "A pressão atmosférica deixa de existir", "A água subterrânea evapora diretamente"], 0),

        ("Geografia", "Difícil", "Quando a mortalidade diminui enquanto a natalidade permanece elevada, qual consequência demográfica tende a ocorrer?",
         ["Redução imediata da população", "Crescimento populacional acelerado", "Desaparecimento das cidades", "Estabilidade obrigatória da população"], 1),

        ("Geografia", "Difícil", "Como a latitude influencia a distribuição da energia solar na Terra?",
         ["A energia solar é igual em todas as latitudes", "A incidência média tende a diminuir em direção aos polos", "Os polos recebem sempre mais energia", "A latitude altera apenas a velocidade dos ventos"], 1),

        ("Geografia", "Difícil", "O que acontece nas bordas transformantes entre placas tectônicas?",
         ["As placas deslizam lateralmente uma em relação à outra", "As placas deixam de se movimentar", "Uma placa sempre afunda sob a outra", "As placas se afastam e criam oceanos obrigatoriamente"], 0),

        ("Geografia", "Difícil", "O que representa o Produto Interno Bruto (PIB) de um país?",
         ["A quantidade de habitantes", "O valor dos bens e serviços finais produzidos em seu território", "Apenas o volume das exportações", "O total de recursos naturais existentes"], 1),

        ("Geografia", "Difícil", "Por que as projeções cartográficas apresentam distorções?",
         ["Porque os mapas não utilizam escalas", "Porque é impossível representar perfeitamente uma superfície esférica em um plano", "Porque os continentes mudam de posição diariamente", "Porque as coordenadas geográficas não existem"], 1),

        ("Geografia", "Difícil", "O que é um divisor de águas?",
         ["O ponto mais profundo de um oceano", "Uma linha de relevo que separa bacias hidrográficas", "A nascente de todos os rios", "Uma corrente marítima de grande velocidade"], 1),

        # --------------------------------------------------
        # PORTUGUÊS - FÁCIL
        # --------------------------------------------------

        ("Português", "Fácil", "Qual das palavras abaixo é um substantivo próprio?",
         ["Cidade", "Ana", "Caderno", "Escola"], 1),

        ("Português", "Fácil", "Na frase 'Os alunos estudam diariamente', qual é o verbo?",
         ["Alunos", "Estudam", "Diariamente", "Os"], 1),

        ("Português", "Fácil", "Qual palavra é sinônimo de feliz?",
         ["Triste", "Alegre", "Bravo", "Cansado"], 1),

        ("Português", "Fácil", "Qual é o antônimo de claro?",
         ["Brilhante", "Iluminado", "Escuro", "Transparente"], 2),

        ("Português", "Fácil", "Qual sinal de pontuação é utilizado normalmente no final de uma pergunta direta?",
         ["Ponto final", "Vírgula", "Ponto de interrogação", "Dois-pontos"], 2),

        ("Português", "Fácil", "Qual é o plural da palavra animal?",
         ["Animals", "Animales", "Animais", "Animalis"], 2),

        ("Português", "Fácil", "Qual palavra é um adjetivo?",
         ["Casa", "Correr", "Bonito", "Mesa"], 2),

        ("Português", "Fácil", "Quantas sílabas possui a palavra 'casa'?",
         ["Uma", "Duas", "Três", "Quatro"], 1),

        ("Português", "Fácil", "Qual palavra deve iniciar uma frase?",
         ["Sempre com letra minúscula", "Com letra maiúscula", "Com número", "Com vírgula"], 1),

        ("Português", "Fácil", "Na frase 'Estudei, mas não terminei', a palavra 'mas' indica:",
         ["Adição", "Oposição", "Conclusão", "Explicação"], 1),

        # --------------------------------------------------
        # PORTUGUÊS - MÉDIO
        # --------------------------------------------------

        ("Português", "Médio", "Qual frase apresenta o uso correto da crase?",
         ["Vou à escola.", "Vou há escola.", "Vou a à escola.", "Vou á escola."], 0),

        ("Português", "Médio", "Qual frase apresenta concordância verbal correta?",
         ["As crianças brinca no pátio.", "As crianças brincam no pátio.", "As crianças brincamos no pátio.", "As crianças brincar no pátio."], 1),

        ("Português", "Médio", "Qual frase substitui corretamente o nome João por um pronome oblíquo?",
         ["Maria encontrou-lhe no mercado.", "Maria encontrou-o no mercado.", "Maria encontrou-se ele no mercado.", "Maria encontrou-nos João no mercado."], 1),

        ("Português", "Médio", "Na frase 'Não saí porque estava cansado', a oração iniciada por 'porque' expressa:",
         ["Causa", "Finalidade", "Condição", "Comparação"], 0),

        ("Português", "Médio", "Qual destas palavras é paroxítona?",
         ["Café", "Fácil", "Médico", "Abacaxi"], 1),

        ("Português", "Médio", "Qual frase está na voz passiva?",
         ["A equipe escreveu o relatório.", "O relatório foi escrito pela equipe.", "A equipe escreverá o relatório.", "A equipe escreve relatórios."], 1),

        ("Português", "Médio", "Qual é uma função comum do ponto e vírgula?",
         ["Indicar sempre uma pergunta", "Separar partes de um período que já contêm vírgulas", "Substituir todas as letras maiúsculas", "Indicar o final obrigatório de qualquer texto"], 1),

        ("Português", "Médio", "Na frase 'Seus olhos eram estrelas', qual figura de linguagem aparece?",
         ["Metáfora", "Onomatopeia", "Hipérbole", "Personificação"], 0),

        ("Português", "Médio", "Na frase 'Se eu estudasse mais, teria melhores resultados', o verbo 'estudasse' está em qual modo e tempo?",
         ["Indicativo presente", "Subjuntivo pretérito imperfeito", "Imperativo afirmativo", "Indicativo futuro"], 1),

        ("Português", "Médio", "Na frase 'Chegaram cedo os convidados', qual é o sujeito?",
         ["Cedo", "Chegaram", "Os convidados", "Sujeito inexistente"], 2),

        # --------------------------------------------------
        # PORTUGUÊS - DIFÍCIL
        # --------------------------------------------------

        ("Português", "Difícil", "Na frase 'Embora estivesse chovendo, saímos', a oração iniciada por 'embora' é:",
         ["Subordinada adverbial causal", "Subordinada adverbial concessiva", "Subordinada adverbial final", "Subordinada adverbial consecutiva"], 1),

        ("Português", "Difícil", "Em 'A professora entregou os livros aos alunos', quais são, respectivamente, o objeto direto e o objeto indireto?",
         ["A professora e os alunos", "Os livros e aos alunos", "Entregou e livros", "Aos alunos e a professora"], 1),

        ("Português", "Difícil", "Segundo a norma-padrão, qual construção está adequada quando 'assistir' significa ver um filme?",
         ["Assisti o filme.", "Assisti ao filme.", "Assisti no filme.", "Assisti pelo filme."], 1),

        ("Português", "Difícil", "Qual pontuação está correta para separar um vocativo?",
         ["Samuel venha aqui.", "Samuel, venha aqui.", "Samuel: venha, aqui.", "Samuel venha, aqui."], 1),

        ("Português", "Difícil", "Qual frase apresenta o uso correto do verbo impessoal 'haver' no sentido de existir?",
         ["Houveram problemas ontem.", "Haviam problemas ontem.", "Houve problemas ontem.", "Haviam existido problemas ontem."], 2),

        ("Português", "Difícil", "Na frase 'É fundamental que todos participem', a oração 'que todos participem' exerce a função de:",
         ["Objeto direto", "Sujeito oracional", "Adjunto adverbial de tempo", "Predicativo do objeto"], 1),

        ("Português", "Difícil", "Em 'Marina comprou um livro. Ela começou a leitura ontem', o pronome 'Ela' retoma:",
         ["O livro", "A leitura", "Marina", "Ontem"], 2),

        ("Português", "Difícil", "Qual conjunção estabelece uma relação de oposição?",
         ["Portanto", "Mas", "Porque", "Logo"], 1),

        ("Português", "Difícil", "Na frase 'Os atletas chegaram cansados', a palavra 'cansados' funciona como:",
         ["Objeto direto", "Predicativo do sujeito", "Adjunto adnominal do objeto", "Complemento nominal"], 1),

        ("Português", "Difícil", "Qual é a função principal do pronome relativo 'cujo'?",
         ["Indicar posse e relacionar dois termos", "Expressar uma pergunta direta", "Substituir sempre um verbo", "Indicar uma ordem"], 0),

        # --------------------------------------------------
        # CIÊNCIAS - FÁCIL
        # --------------------------------------------------

        ("Ciências", "Fácil", "Qual é a unidade básica estrutural e funcional dos seres vivos?",
         ["Átomo", "Célula", "Órgão", "Tecido"], 1),

        ("Ciências", "Fácil", "A que temperatura a água pura congela, sob pressão atmosférica normal?",
         ["0 °C", "10 °C", "50 °C", "100 °C"], 0),

        ("Ciências", "Fácil", "Qual processo permite às plantas produzir matéria orgânica utilizando luz?",
         ["Respiração", "Fotossíntese", "Digestão", "Fermentação"], 1),

        ("Ciências", "Fácil", "Qual é o satélite natural da Terra?",
         ["Marte", "Sol", "Lua", "Vênus"], 2),

        ("Ciências", "Fácil", "Qual grupo de animais alimenta seus filhotes com leite?",
         ["Répteis", "Anfíbios", "Mamíferos", "Peixes"], 2),

        ("Ciências", "Fácil", "Qual órgão bombeia o sangue pelo corpo humano?",
         ["Pulmão", "Coração", "Estômago", "Rim"], 1),

        ("Ciências", "Fácil", "Em qual estado físico se encontra o gelo?",
         ["Gasoso", "Líquido", "Sólido", "Plasma"], 2),

        ("Ciências", "Fácil", "Qual gás é utilizado pelas células humanas na respiração aeróbica?",
         ["Nitrogênio", "Oxigênio", "Hélio", "Hidrogênio"], 1),

        ("Ciências", "Fácil", "Qual grupo de seres vivos geralmente ocupa a posição de produtor em uma cadeia alimentar terrestre?",
         ["Plantas", "Carnívoros", "Fungos decompositores", "Animais herbívoros"], 0),

        ("Ciências", "Fácil", "Qual é a principal fonte de energia para a maioria dos ecossistemas terrestres?",
         ["Lua", "Sol", "Vento", "Solo"], 1),

        # --------------------------------------------------
        # CIÊNCIAS - MÉDIO
        # --------------------------------------------------

        ("Ciências", "Médio", "Qual organela celular está diretamente relacionada à produção de ATP durante a respiração celular?",
         ["Ribossomo", "Mitocôndria", "Lisossomo", "Complexo golgiense"], 1),

        ("Ciências", "Médio", "Quais partículas estão presentes no núcleo de um átomo?",
         ["Elétrons e fótons", "Prótons e nêutrons", "Nêutrons e elétrons", "Prótons e elétrons"], 1),

        ("Ciências", "Médio", "Em temperatura ambiente, uma solução com pH 4 é classificada como:",
         ["Ácida", "Neutra", "Básica", "Sempre salina"], 0),

        ("Ciências", "Médio", "Qual princípio está associado à primeira lei de Newton?",
         ["Ação e reação", "Inércia", "Gravitação universal", "Conservação da energia"], 1),

        ("Ciências", "Médio", "Um objeto possui massa de 200 g e volume de 50 cm³. Qual é sua densidade?",
         ["2 g/cm³", "3 g/cm³", "4 g/cm³", "5 g/cm³"], 2),

        ("Ciências", "Médio", "Qual método pode separar areia misturada à água?",
         ["Destilação fracionada", "Filtração", "Imantação", "Cromatografia gasosa"], 1),

        ("Ciências", "Médio", "O que é um gene?",
         ["Uma organela responsável pela digestão", "Um segmento de DNA que contém informação hereditária", "Um tipo de tecido muscular", "Uma molécula de gordura"], 1),

        ("Ciências", "Médio", "Em uma cadeia alimentar, como ocorre o fluxo de energia?",
         ["Dos consumidores para o Sol", "Dos produtores para os consumidores", "A energia retorna integralmente aos produtores", "A energia é criada pelos decompositores"], 1),

        ("Ciências", "Médio", "Em um circuito elétrico simples em série, como se comporta a corrente elétrica nos componentes?",
         ["Possui o mesmo valor em todos os componentes", "É sempre zero no último componente", "Aumenta obrigatoriamente após cada componente", "É diferente em cada ponto por definição"], 0),

        ("Ciências", "Médio", "Em qual estrutura dos pulmões ocorre principalmente a troca gasosa entre o ar e o sangue?",
         ["Traqueia", "Brônquios", "Alvéolos", "Laringe"], 2),

        # --------------------------------------------------
        # CIÊNCIAS - DIFÍCIL
        # --------------------------------------------------

        ("Ciências", "Difícil", "Qual é o principal resultado cromossômico da meiose em uma espécie diploide?",
         ["Formação de células com o dobro dos cromossomos", "Formação de células com metade do número de cromossomos", "Duplicação permanente de todos os cromossomos", "Formação exclusiva de células idênticas"], 1),

        ("Ciências", "Difícil", "Em um caso de dominância completa, como um alelo dominante se comporta em um indivíduo heterozigoto?",
         ["Não é expresso", "É expresso no fenótipo", "Desaparece do DNA", "Transforma o outro alelo em dominante"], 1),

        ("Ciências", "Difícil", "O que caracteriza uma reação endotérmica?",
         ["Liberação de calor para o ambiente", "Absorção de calor do ambiente", "Ausência de troca de energia", "Transformação obrigatória em gás"], 1),

        ("Ciências", "Difícil", "Um corpo de massa 2 kg sofre aceleração de 3 m/s². Qual força resultante atua sobre ele?",
         ["3 N", "5 N", "6 N", "9 N"], 2),

        ("Ciências", "Difícil", "Em um resistor de 4 Ω submetido a uma tensão de 12 V, qual é a corrente elétrica?",
         ["2 A", "3 A", "4 A", "6 A"], 1),

        ("Ciências", "Difícil", "Uma solução de pH 3 possui concentração de íons H+ quantas vezes maior que uma solução de pH 5?",
         ["2 vezes", "10 vezes", "100 vezes", "1.000 vezes"], 2),

        ("Ciências", "Difícil", "Qual é a ideia central da seleção natural?",
         ["Todos os indivíduos possuem exatamente as mesmas chances reprodutivas", "Características hereditárias vantajosas podem aumentar de frequência nas populações", "Os organismos escolhem voluntariamente suas mutações", "As espécies nunca sofrem mudanças ao longo do tempo"], 1),

        ("Ciências", "Difícil", "O que caracteriza a sucessão ecológica?",
         ["Mudanças graduais na composição de uma comunidade ao longo do tempo", "Desaparecimento obrigatório de todos os seres vivos", "Ausência permanente de alterações ambientais", "Transformação de produtores em consumidores"], 0),

        ("Ciências", "Difícil", "Em uma reação de oxidação, o que acontece com a espécie química oxidada?",
         ["Ganha elétrons", "Perde elétrons", "Deixa de possuir núcleos", "Transforma todos os prótons em nêutrons"], 1),

        ("Ciências", "Difícil", "O que significa dizer que a replicação do DNA é semiconservativa?",
         ["Cada molécula nova possui duas fitas antigas", "Cada molécula nova possui uma fita antiga e uma fita recém-sintetizada", "Cada molécula nova possui somente RNA", "As moléculas novas não possuem relação com a molécula original"], 1),

        # --------------------------------------------------
        # HISTÓRIA - FÁCIL
        # --------------------------------------------------

        ("História", "Fácil", "Em que ano foi proclamada a Independência do Brasil?",
         ["1500", "1822", "1889", "1922"], 1),

        ("História", "Fácil", "Em que ano foi assinada a Lei Áurea no Brasil?",
         ["1822", "1850", "1888", "1889"], 2),

        ("História", "Fácil", "Em qual civilização antiga foram construídas as grandes pirâmides de Gizé?",
         ["Romana", "Egípcia", "Grega", "Persa"], 1),

        ("História", "Fácil", "Qual período histórico ocorreu entre a Antiguidade e a Idade Moderna?",
         ["Pré-História", "Idade Média", "Idade Contemporânea", "Renascimento Industrial"], 1),

        ("História", "Fácil", "Em que ano ocorreu a chegada da expedição portuguesa ao território que hoje chamamos Brasil?",
         ["1492", "1500", "1530", "1600"], 1),

        ("História", "Fácil", "Em que data é celebrada a Proclamação da República no Brasil?",
         ["7 de setembro", "15 de novembro", "21 de abril", "13 de maio"], 1),

        ("História", "Fácil", "Entre quais anos ocorreu a Segunda Guerra Mundial?",
         ["1914 e 1918", "1929 e 1933", "1939 e 1945", "1946 e 1950"], 2),

        ("História", "Fácil", "Quem assinou a Lei Áurea, em 1888?",
         ["Dom Pedro I", "Princesa Isabel", "Getúlio Vargas", "Deodoro da Fonseca"], 1),

        ("História", "Fácil", "Qual civilização da Antiguidade se desenvolveu na Península Itálica e construiu um grande império?",
         ["Egípcia", "Romana", "Mesopotâmica", "Fenícia"], 1),

        ("História", "Fácil", "Quem foi o primeiro presidente do Brasil?",
         ["Dom Pedro II", "Deodoro da Fonseca", "Getúlio Vargas", "Floriano Peixoto"], 1),

        # --------------------------------------------------
        # HISTÓRIA - MÉDIO
        # --------------------------------------------------

        ("História", "Médio", "Em qual país começou a Revolução Industrial?",
         ["França", "Inglaterra", "Portugal", "Espanha"], 1),

        ("História", "Médio", "Em que ano começou a Revolução Francesa?",
         ["1776", "1789", "1815", "1848"], 1),

        ("História", "Médio", "Qual característica marcou principalmente a sociedade feudal europeia?",
         ["Produção industrial mecanizada", "Relações de dependência ligadas à terra e às obrigações senhoriais", "Predomínio das grandes empresas multinacionais", "Igualdade econômica entre todos os grupos"], 1),

        ("História", "Médio", "Qual atividade econômica teve grande importância na colonização portuguesa do Brasil durante parte do período colonial?",
         ["Produção açucareira", "Indústria automobilística", "Extração de petróleo em plataformas", "Produção de computadores"], 0),

        ("História", "Médio", "Entre quais anos ocorreu a Primeira Guerra Mundial?",
         ["1905 e 1909", "1914 e 1918", "1920 e 1924", "1939 e 1945"], 1),

        ("História", "Médio", "Em quais anos ocorreu o Estado Novo de Getúlio Vargas?",
         ["1930 a 1934", "1937 a 1945", "1946 a 1950", "1951 a 1954"], 1),

        ("História", "Médio", "O que caracterizou a Guerra Fria?",
         ["Uma guerra direta e permanente entre Estados Unidos e União Soviética", "Uma rivalidade política, econômica, militar e ideológica entre as duas potências", "Uma disputa territorial entre países africanos", "Uma guerra exclusivamente comercial entre países europeus"], 1),

        ("História", "Médio", "Qual acontecimento legal marcou oficialmente o fim da escravidão no Brasil?",
         ["Lei do Ventre Livre", "Lei Eusébio de Queirós", "Lei Áurea", "Constituição de 1891"], 2),

        ("História", "Médio", "Qual foi uma consequência política da Revolução de 1930 no Brasil?",
         ["A chegada de Getúlio Vargas ao poder", "A proclamação da independência", "O início do governo de Dom Pedro II", "A criação do Estado Novo imediatamente em 1930"], 0),

        ("História", "Médio", "Em que ano foi promulgada a atual Constituição brasileira?",
         ["1964", "1979", "1985", "1988"], 3),

        # --------------------------------------------------
        # HISTÓRIA - DIFÍCIL
        # --------------------------------------------------

        ("História", "Difícil", "Qual foi o objetivo principal do Tratado de Tordesilhas, assinado em 1494?",
         ["Encerrar a Guerra dos Cem Anos", "Dividir áreas de exploração entre Portugal e Espanha", "Proibir a navegação no Atlântico", "Estabelecer a independência das colônias americanas"], 1),

        ("História", "Difícil", "Qual princípio econômico estava associado ao mercantilismo europeu?",
         ["Livre comércio sem intervenção estatal", "Acumulação de metais preciosos e controle comercial", "Fim dos monopólios coloniais", "Eliminação das práticas protecionistas"], 1),

        ("História", "Difícil", "Qual foi uma consequência dos cercamentos de terras na Inglaterra, durante a transição para a industrialização?",
         ["Aumento da propriedade comunal", "Deslocamento de parte da população rural e ampliação da mão de obra disponível", "Fim definitivo do trabalho assalariado", "Redução da produção agrícola comercial"], 1),

        ("História", "Difícil", "Qual foi um dos principais resultados da Revolução Haitiana?",
         ["A independência do Haiti após uma revolta contra a escravidão e o domínio colonial", "A anexação do Haiti pela França", "A criação de uma monarquia espanhola", "O retorno do Haiti ao controle britânico"], 0),

        ("História", "Difícil", "Qual foi um dos objetivos do Congresso de Viena, realizado após as guerras napoleônicas?",
         ["Expandir as repúblicas socialistas europeias", "Restabelecer o equilíbrio político e as monarquias tradicionais", "Criar a Organização das Nações Unidas", "Acabar com todas as fronteiras europeias"], 1),

        ("História", "Difícil", "Qual característica marcou o processo de Independência do Brasil em 1822?",
         ["Implantação imediata de uma república", "Manutenção da monarquia sob Dom Pedro I", "Abolição imediata da escravidão", "Divisão do território em várias repúblicas"], 1),

        ("História", "Difícil", "O que estabeleceu a Lei do Ventre Livre, de 1871?",
         ["A liberdade imediata de todos os escravizados", "A liberdade jurídica dos filhos de mulheres escravizadas nascidos a partir da lei, sob condições previstas nela", "A proibição do trabalho assalariado", "A restauração do tráfico transatlântico"], 1),

        ("História", "Difícil", "Qual característica marcou o Estado Novo brasileiro?",
         ["Descentralização política e ampla autonomia partidária", "Centralização do poder e restrição das liberdades políticas", "Retorno imediato à monarquia", "Ausência de intervenção estatal na economia"], 1),

        ("História", "Difícil", "A Crise dos Mísseis de Cuba, em 1962, esteve relacionada a qual contexto?",
         ["Disputa entre Estados Unidos e União Soviética durante a Guerra Fria", "Independência dos países africanos", "Unificação da Alemanha", "Fim da Primeira Guerra Mundial"], 0),

        ("História", "Difícil", "Entre quais anos ocorreu a ditadura militar brasileira?",
         ["1930 a 1945", "1946 a 1964", "1964 a 1985", "1988 a 2002"], 2),
    ]

    for subject, difficulty, prompt, choices, correct_index in questions:

        existing = connection.execute(
            """
            SELECT id
            FROM questions
            WHERE prompt = ?
              AND subject = ?
              AND difficulty = ?
            """,
            (prompt, subject, difficulty),
        ).fetchone()

        if existing:
            continue

        cursor = connection.execute(
            """
            INSERT INTO questions (prompt, subject, difficulty)
            VALUES (?, ?, ?)
            """,
            (prompt, subject, difficulty),
        )

        question_id = cursor.lastrowid

        connection.executemany(
            """
            INSERT INTO choices (question_id, text, is_correct)
            VALUES (?, ?, ?)
            """,
            [
                (question_id, choice, int(index == correct_index))
                for index, choice in enumerate(choices)
            ],
        )

# FIM DA ALTERAÇÃO 3
# ==========================================================
