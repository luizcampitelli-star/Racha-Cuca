import tkinter as tk
from tkinter import messagebox
import sqlite3
import random
from datetime import datetime
import hashlib

# ============================================================
# CONFIGURAÇÕES
# ============================================================
TAMANHO = 4
TOTAL_PECAS = TAMANHO * TAMANHO
MAX_PLAYERS = 4

LEVELS = [
    {"moves": 0, "label": "1"},
    {"moves": 15, "label": "2"},
    {"moves": 25, "label": "3"},
    {"moves": 35, "label": "4"},
    {"moves": 50, "label": "5"},
    {"moves": 70, "label": "6"},
    {"moves": 100, "label": "7"},
    {"moves": 150, "label": "8"},
    {"moves": 200, "label": "9"},
    {"moves": 300, "label": "10"},
]

DB_NAME = "rachacuca.db"

# ============================================================
# BANCO DE DADOS (SQLite)
# ============================================================
def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # Tabela de usuários
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    # Tabela de ranking
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS ranking (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            moves INTEGER NOT NULL,
            level INTEGER NOT NULL,
            players INTEGER NOT NULL,
            date TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def cadastrar_usuario(username, password):
    if not username or not password:
        return False, "Preencha todos os campos."
    if len(username) < 3:
        return False, "Us deve ter pelo menos 3 caracteres."
    if len(password) < 3:
        return False, "Senha deve ter pelo menos 3 caracteres."

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO users (username, password, created_at) VALUES (?, ?, ?)",
            (username, hash_password(password), datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        )
        conn.commit()
        return True, "Us cadastrado com sucesso!"
    except sqlite3.IntegrityError:
        return False, "Esse usuário já existe."
    finally:
        conn.close()

def autenticar_usuario(username, password):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id FROM users WHERE username = ? AND password = ?",
        (username, hash_password(password))
    )
    resultado = cursor.fetchone()
    conn.close()
    return resultado is not None

def adicionar_pontuacao(username, moves, level, players):
    if moves <= 0:
        return
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO ranking (username, moves, level, players, date) VALUES (?, ?, ?, ?, ?)",
        (username, moves, level + 1, players, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    )
    conn.commit()

    # Mantém apenas as 20 melhores pontuações
    cursor.execute("""
        DELETE FROM ranking
        WHERE id NOT IN (
            SELECT id FROM ranking
            ORDER BY moves ASC
            LIMIT 20
        )
    """)
    conn.commit()
    conn.close()

def carregar_ranking(limit=10):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT username, moves, level, players, date
        FROM ranking
        ORDER BY moves ASC
        LIMIT ?
    """, (limit,))
    resultados = cursor.fetchall()
    conn.close()
    return resultados

def limpar_ranking():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM ranking")
    conn.commit()
    conn.close()

# ============================================================
# TELA DE LOGIN
# ============================================================
class LoginWindow:
    def __init__(self, root):
        self.root = root
        self.root.title("Login - Racha Cuca")
        self.root.geometry("420x480")
        self.root.configure(bg="#0b1a33")
        self.root.resizable(False, False)

        # Centraliza a janela
        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() // 2) - (420 // 2)
        y = (self.root.winfo_screenheight() // 2) - (480 // 2)
        self.root.geometry(f"420x480+{x}+{y}")

        init_db()

        # Título
        tk.Label(
            self.root, text="🧩 Racha Cuca",
            font=("Segoe UI", 26, "bold"),
            fg="#f0f6ff", bg="#0b1a33"
        ).pack(pady=(40, 5))

        tk.Label(
            self.root, text="Faça login para jogar",
            font=("Segoe UI", 11),
            fg="#a0b8d8", bg="#0b1a33"
        ).pack(pady=(0, 25))

        # Frame do formulário
        form = tk.Frame(self.root, bg="#0b1a33")
        form.pack(pady=10)

        tk.Label(form, text="Us", font=("Segoe UI", 11), fg="#d6e4ff", bg="#0b1a33").pack(anchor="w")
        self.entry_user = tk.Entry(form, font=("Segoe UI", 12), width=28, relief="flat", bg="#1a2a45", fg="white", insertbackground="white")
        self.entry_user.pack(pady=(3, 12), ipady=6)

        tk.Label(form, text="Senha", font=("Segoe UI", 11), fg="#d6e4ff", bg="#0b1a33").pack(anchor="w")
        self.entry_pass = tk.Entry(form, font=("Segoe UI", 12), width=28, show="•", relief="flat", bg="#1a2a45", fg="white", insertbackground="white")
        self.entry_pass.pack(pady=(3, 20), ipady=6)

        # Botões
        tk.Button(
            self.root, text="Entrar", font=("Segoe UI", 12, "bold"),
            bg="#f5b042", fg="#1d2a3f", relief="flat", width=22, pady=6,
            command=self.fazer_login, cursor="hand2"
        ).pack(pady=5)

        tk.Button(
            self.root, text="Cadastrar", font=("Segoe UI", 11),
            bg="#3d5f8a", fg="white", relief="flat", width=22, pady=5,
            command=self.fazer_cadastro, cursor="hand2"
        ).pack(pady=5)

        self.lbl_msg = tk.Label(self.root, text="", font=("Segoe UI", 10), fg="#f5d742", bg="#0b1a33")
        self.lbl_msg.pack(pady=15)

        # Enter para logar
        self.root.bind("<Return>", lambda e: self.fazer_login())

        self.entry_user.focus()

    def fazer_login(self):
        username = self.entry_user.get().strip()
        password = self.entry_pass.get().strip()

        if autenticar_usuario(username, password):
            self.root.destroy()
            abrir_jogo(username)
        else:
            self.lbl_msg.config(text="❌ Usuário ou senha incorretos", fg="#ff6b6b")

    def fazer_cadastro(self):
        username = self.entry_user.get().strip()
        password = self.entry_pass.get().strip()

        sucesso, mensagem = cadastrar_usuario(username, password)
        if sucesso:
            self.lbl_msg.config(text="✅ " + mensagem, fg="#2e9b6b")
        else:
            self.lbl_msg.config(text="❌ " + mensagem, fg="#ff6b6b")

# ============================================================
# JOGO PRINCIPAL
# ============================================================
class RachaCuca:
    def __init__(self, root, username):
        self.root = root
        self.username = username
        self.root.title(f"🧩 Racha Cuca · {username}")
        self.root.configure(bg="#0b1a33")

        # Estado do jogo
        self.pecas = []
        self.vazio_index = TOTAL_PECAS - 1
        self.movimentos = 0
        self.jogo_finalizado = False
        self.current_level = 0
        self.players = 1
        self.current_player = 0
        self.game_started = False

        # Interface
        self.criar_interface()
        self.iniciar_jogo()

    def criar_interface(self):
        # Título + usuário logado
        top = tk.Frame(self.root, bg="#0b1a33")
        top.pack(pady=(25, 5), fill="x")

        tk.Label(
            top, text="🧩 Racha Cuca",
            font=("Segoe UI", 26, "bold"),
            fg="#f0f6ff", bg="#0b1a33"
        ).pack()

        tk.Label(
            top, text=f"👤 Logado como: {self.username}",
            font=("Segoe UI", 11),
            fg="#a0b8d8", bg="#0b1a33"
        ).pack(pady=(2, 0))

        # Barra de informações
        info_frame = tk.Frame(self.root, bg="#0b1a33")
        info_frame.pack(pady=8)

        self.lbl_movimentos = tk.Label(
            info_frame, text="Mov: 0",
            font=("Segoe UI", 13), fg="#d6e4ff", bg="#1a2a45",
            padx=16, pady=6
        )
        self.lbl_movimentos.pack(side="left", padx=6)

        self.lbl_nivel = tk.Label(
            info_frame, text="⭐ Nível 1",
            font=("Segoe UI", 13), fg="#d6e4ff", bg="#1a2a45",
            padx=16, pady=6
        )
        self.lbl_nivel.pack(side="left", padx=6)

        self.lbl_players = tk.Label(
            info_frame, text="👥 1J",
            font=("Segoe UI", 13), fg="#d6e4ff", bg="#1a2a45",
            padx=16, pady=6
        )
        self.lbl_players.pack(side="left", padx=6)

        # Botões principais
        btn_frame = tk.Frame(self.root, bg="#0b1a33")
        btn_frame.pack(pady=8)

        tk.Button(
            btn_frame, text="🔄 Novo", font=("Segoe UI", 11, "bold"),
            bg="#f5b042", fg="#1d2a3f", relief="flat", padx=16, pady=5,
            command=self.novo_jogo, cursor="hand2"
        ).pack(side="left", padx=5)

        tk.Button(
            btn_frame, text="🗑️ Reset Ranking", font=("Segoe UI", 10),
            bg="#3d5f8a", fg="white", relief="flat", padx=12, pady=5,
            command=self.reset_ranking, cursor="hand2"
        ).pack(side="left", padx=5)

        # Controles multiplayer
        multi_frame = tk.Frame(self.root, bg="#0b1a33")
        multi_frame.pack(pady=6)

        tk.Button(
            multi_frame, text="➕ Jogador", font=("Segoe UI", 10),
            bg="#3d5f8a", fg="white", relief="flat", padx=12, pady=4,
            command=self.adicionar_jogador, cursor="hand2"
        ).pack(side="left", padx=4)

        tk.Button(
            multi_frame, text="➖ Jogador", font=("Segoe UI", 10),
            bg="#b54a4a", fg="white", relief="flat", padx=12, pady=4,
            command=self.remover_jogador, cursor="hand2"
        ).pack(side="left", padx=4)

        self.lbl_turno = tk.Label(
            multi_frame, text="🎯 Modo Solo",
            font=("Segoe UI", 12, "bold"),
            fg="#f5b042", bg="#0b1a33"
        )
        self.lbl_turno.pack(side="left", padx=15)

        # Grid do jogo
        self.grid_frame = tk.Frame(self.root, bg="#0d1b30", padx=12, pady=12)
        self.grid_frame.pack(pady=12)

        self.botoes = []
        for i in range(TOTAL_PECAS):
            btn = tk.Button(
                self.grid_frame,
                text="",
                font=("Segoe UI", 22, "bold"),
                width=4, height=2,
                bg="#2d4d7c", fg="white",
                relief="raised", bd=4,
                command=lambda idx=i: self.on_tile_click(idx),
                cursor="hand2"
            )
            btn.grid(row=i // TAMANHO, column=i % TAMANHO, padx=5, pady=5)
            self.botoes.append(btn)

        # Mensagem
        self.lbl_mensagem = tk.Label(
            self.root, text="",
            font=("Segoe UI", 14, "bold"),
            fg="#f5d742", bg="#0b1a33",
            wraplength=500
        )
        self.lbl_mensagem.pack(pady=10)

        # Ranking
        ranking_frame = tk.LabelFrame(
            self.root, text="🏆 MELHORES PONTUAÇÕES (menos movimentos)",
            font=("Segoe UI", 11, "bold"),
            fg="#c8dfff", bg="#0b1a33",
            labelanchor="n"
        )
        ranking_frame.pack(padx=20, pady=10, fill="x")

        self.ranking_listbox = tk.Listbox(
            ranking_frame,
            font=("Consolas", 11),
            bg="#1a2a45", fg="#dce7ff",
            height=7, width=60,
            selectbackground="#3f66a0",
            relief="flat", bd=0
        )
        self.ranking_listbox.pack(padx=10, pady=8, fill="x")

        # Botões inferiores
        footer = tk.Frame(self.root, bg="#0b1a33")
        footer.pack(pady=(5, 20))

        tk.Button(
            footer, text="Limpar ranking", font=("Segoe UI", 10),
            bg="#3d5f8a", fg="white", relief="flat", padx=14, pady=5,
            command=self.limpar_ranking_ui, cursor="hand2"
        ).pack(side="left", padx=6)

        tk.Button(
            footer, text="⬆ Próximo Nível", font=("Segoe UI", 10, "bold"),
            bg="#2e9b6b", fg="white", relief="flat", padx=14, pady=5,
            command=self.proximo_nivel, cursor="hand2"
        ).pack(side="left", padx=6)

        # Bind teclado
        self.root.bind("<Up>", lambda e: self.mover_teclado("up"))
        self.root.bind("<Down>", lambda e: self.mover_teclado("down"))
        self.root.bind("<Left>", lambda e: self.mover_teclado("left"))
        self.root.bind("<Right>", lambda e: self.mover_teclado("right"))

        self.atualizar_ranking()

    def gerar_estado_solucionavel(self):
        arr = list(range(1, TOTAL_PECAS)) + [0]
        tentativas = 0
        while tentativas < 1000:
            random.shuffle(arr)
            if self.is_solucionavel(arr):
                return arr
            tentativas += 1
        return [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 0, 15]

    def is_solucionavel(self, arr):
        inversoes = 0
        for i in range(len(arr)):
            if arr[i] == 0:
                continue
            for j in range(i + 1, len(arr)):
                if arr[j] == 0:
                    continue
                if arr[i] > arr[j]:
                    inversoes += 1
        linha_vazio = arr.index(0) // TAMANHO + 1
        if TAMANHO % 2 == 1:
            return inversoes % 2 == 0
        return (inversoes + linha_vazio) % 2 == 0

    def iniciar_jogo(self):
        self.pecas = self.gerar_estado_solucionavel()
        self.vazio_index = self.pecas.index(0)
        self.movimentos = 0
        self.jogo_finalizado = False
        self.game_started = True
        self.current_player = 0
        self.lbl_mensagem.config(text="")
        self.atualizar_interface()
        self.atualizar_turno()

    def atualizar_interface(self):
        for i, valor in enumerate(self.pecas):
            btn = self.botoes[i]
            if valor == 0:
                btn.config(text="", bg="#0d1b30", state="disabled")
            else:
                btn.config(text=str(valor), bg="#2d4d7c", state="normal", fg="white")

        self.lbl_movimentos.config(text=f"Mov: {self.movimentos}")
        self.lbl_nivel.config(text=f"⭐ Nível {LEVELS[self.current_level]['label']}")
        self.lbl_players.config(text=f"👥 {self.players}J")

    def atualizar_turno(self):
        if self.players == 1:
            self.lbl_turno.config(text="🎯 Modo Solo", fg="#f5b042")
        else:
            self.lbl_turno.config(
                text=f"Vez: Jogador {self.current_player + 1}",
                fg="#f5b042" if self.current_player == 0 else "#42b0f5"
            )

    def on_tile_click(self, index):
        if self.jogo_finalizado or not self.game_started:
            return
        if self.pecas[index] == 0:
            return
        self.mover_peca(index)

    def mover_peca(self, index):
        if self.jogo_finalizado:
            return False

        linha_vazio = self.vazio_index // TAMANHO
        col_vazio = self.vazio_index % TAMANHO
        linha_peca = index // TAMANHO
        col_peca = index % TAMANHO

        if (abs(linha_vazio - linha_peca) + abs(col_vazio - col_peca)) == 1:
            self.pecas[self.vazio_index], self.pecas[index] = self.pecas[index], 0
            self.vazio_index = index
            self.movimentos += 1

            level_limit = LEVELS[self.current_level]["moves"]
            if level_limit > 0 and self.movimentos >= level_limit:
                self.jogo_finalizado = True
                self.lbl_mensagem.config(
                    text=f"⏰ Fim do nível! Limite de {level_limit} movimentos atingido."
                )
                adicionar_pontuacao(self.username, self.movimentos, self.current_level, self.players)
                self.atualizar_ranking()
                return True

            self.atualizar_interface()

            if self.verificar_vitoria():
                self.jogo_finalizado = True
                self.lbl_mensagem.config(
                    text=f"🎉 Parabéns! Nível {LEVELS[self.current_level]['label']} completo! 🎉"
                )
                adicionar_pontuacao(self.username, self.movimentos, self.current_level, self.players)
                self.atualizar_ranking()
                self.root.after(1800, self.proximo_nivel)

            if self.players > 1 and not self.jogo_finalizado:
                self.current_player = (self.current_player + 1) % self.players
                self.atualizar_turno()

            return True
        return False

    def verificar_vitoria(self):
        for i in range(TOTAL_PECAS - 1):
            if self.pecas[i] != i + 1:
                return False
        return self.pecas[-1] == 0

    def mover_teclado(self, direcao):
        if self.jogo_finalizado or not self.game_started:
            return

        linha = self.vazio_index // TAMANHO
        col = self.vazio_index % TAMANHO
        target = -1

        if direcao == "up" and linha < TAMANHO - 1:
            target = self.vazio_index + TAMANHO
        elif direcao == "down" and linha > 0:
            target = self.vazio_index - TAMANHO
        elif direcao == "left" and col < TAMANHO - 1:
            target = self.vazio_index + 1
        elif direcao == "right" and col > 0:
            target = self.vazio_index - 1

        if target != -1:
            self.mover_peca(target)

    def novo_jogo(self):
        self.current_level = 0
        self.iniciar_jogo()
        self.lbl_mensagem.config(text="🔄 Novo jogo iniciado!")

    def proximo_nivel(self):
        if self.current_level < len(LEVELS) - 1:
            self.current_level += 1
            self.iniciar_jogo()
            self.lbl_mensagem.config(
                text=f"🚀 Nível {LEVELS[self.current_level]['label']} iniciado!"
            )
        else:
            self.lbl_mensagem.config(text="🏆 Você completou todos os níveis! Parabéns!")
            self.jogo_finalizado = True

    def adicionar_jogador(self):
        if self.players < MAX_PLAYERS:
            self.players += 1
            self.current_player = 0
            self.atualizar_interface()
            self.atualizar_turno()
            self.lbl_mensagem.config(text=f"👤 Jogador {self.players} adicionado!")
        else:
            self.lbl_mensagem.config(text="⚠️ Máximo de 4 jogadores!")

    def remover_jogador(self):
        if self.players > 1:
            self.players -= 1
            self.current_player = 0
            self.atualizar_interface()
            self.atualizar_turno()
            self.lbl_mensagem.config(text="👤 Jogador removido!")
        else:
            self.lbl_mensagem.config(text="⚠️ Mínimo de 1 jogador!")

    def atualizar_ranking(self):
        self.ranking_listbox.delete(0, tk.END)
        ranking = carregar_ranking()
        if not ranking:
            self.ranking_listbox.insert(tk.END, "   Nenhuma pontuação registrada")
            return

        for idx, (username, moves, level, players, date) in enumerate(ranking, 1):
            texto = f"  #{idx:2}  |  {username:<12}  |  N{level}  |  {moves:3} mov.  |  {players}J"
            self.ranking_listbox.insert(tk.END, texto)

    def reset_ranking(self):
        if messagebox.askyesno("Confirmar", "Resetar ranking?\nTodas as pontuações serão apagadas."):
            limpar_ranking()
            self.atualizar_ranking()
            self.lbl_mensagem.config(text="🗑️ Ranking resetado!")

    def limpar_ranking_ui(self):
        if messagebox.askyesno("Confirmar", "Limpar ranking?\nAs melhores pontuações serão removidas."):
            limpar_ranking()
            self.atualizar_ranking()
            self.lbl_mensagem.config(text="🗑️ Ranking limpo!")

# ============================================================
# FUNÇÕES DE INICIALIZAÇÃO
# ============================================================
def abrir_jogo(username):
    root = tk.Tk()
    root.attributes("-fullscreen", True)

    root.bind("<Escape>", lambda e: root.attributes("-fullscreen", False))
    root.bind("<F11>", lambda e: root.attributes("-fullscreen", not root.attributes("-fullscreen")))

    app = RachaCuca(root, username)
    root.mainloop()

# ============================================================
# EXECUÇÃO
# ============================================================
if __name__ == "__main__":
    root_login = tk.Tk()
    app_login = LoginWindow(root_login)
    root_login.mainloop()