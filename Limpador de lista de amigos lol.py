import os
import sys
import re
import csv
import base64
import requests
import urllib3
from tkinter import messagebox, filedialog
import customtkinter as ctk

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

COR_FUNDO = "#091428"
COR_CARD = "#0A1C38"
COR_DOURADO = "#C89B3C"
COR_DOURADO_HOVER = "#A37B2B"
COR_TEXTO = "#F0E6D2"
COR_VERMELHO = "#B33939"
COR_VERMELHO_HOVER = "#8E2929"

def caminho_recurso(nome_arquivo):
    if hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, nome_arquivo)
    return os.path.join(os.path.abspath("."), nome_arquivo)

def conectar_lcu():
    caminhos = [
        r"C:\Riot Games\League of Legends\lockfile",
        r"D:\Riot Games\League of Legends\lockfile"
    ]
    lockfile_path = next((p for p in caminhos if os.path.exists(p)), None)
    
    if not lockfile_path:
        import subprocess
        cmd = 'wmic PROCESS WHERE name="LeagueClientUx.exe" GET commandline'
        output = subprocess.check_output(cmd, shell=True).decode()
        port = re.search(r'--app-port=([0-9]+)', output).group(1)
        token = re.search(r'--remoting-auth-token=([\w-]+)', output).group(1)
    else:
        with open(lockfile_path, 'r') as f:
            data = f.read().split(':')
            port, token = data[2], data[3]

    auth = base64.b64encode(f"riot:{token}".encode()).decode()
    headers = {"Authorization": f"Basic {auth}"}
    base_url = f"https://127.0.0.1:{port}"
    return base_url, headers

class AppCleaner(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Limpador de Amigos - LoL")
        self.geometry("480x590")
        self.resizable(False, False)
        self.configure(fg_color=COR_FUNDO)

        try:
            ico_path = caminho_recurso("logo.ico")
            self.iconbitmap(ico_path)
            self.after(250, lambda: self.iconbitmap(ico_path))
        except Exception:
            pass

        self.base_url = None
        self.headers = None
        self.pastas = {}
        self.vars_pastas = {}
        self.amigos_cache = []

        self.lbl_titulo = ctk.CTkLabel(
            self, text="LIMPADOR DE AMIGOS - LOL",
            font=ctk.CTkFont(family="Segoe UI", size=21, weight="bold"),
            text_color=COR_DOURADO
        )
        self.lbl_titulo.pack(pady=(20, 2))

        self.lbl_sub = ctk.CTkLabel(
            self, text="Gerenciador de limpeza com proteção de pastas",
            font=ctk.CTkFont(size=12), text_color="#A09B8C"
        )
        self.lbl_sub.pack(pady=(0, 15))

        self.btn_conectar = ctk.CTkButton(
            self, text="1. Conectar ao Cliente do LoL",
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=COR_DOURADO, hover_color=COR_DOURADO_HOVER,
            text_color="#091428", height=38, corner_radius=8,
            command=self.carregar_dados
        )
        self.btn_conectar.pack(fill="x", padx=35)

        self.lbl_status = ctk.CTkLabel(
            self, text="Aguardando conexão com o cliente...",
            font=ctk.CTkFont(size=12), text_color="#A09B8C"
        )
        self.lbl_status.pack(pady=(8, 12))

        self.lbl_instrucao = ctk.CTkLabel(
            self, text="Marque as pastas que deseja PROTEGER:",
            font=ctk.CTkFont(size=13, weight="bold"), text_color=COR_TEXTO
        )
        self.lbl_instrucao.pack(anchor="w", padx=38, pady=(0, 5))

        self.scroll_pastas = ctk.CTkScrollableFrame(
            self, fg_color=COR_CARD, border_color=COR_DOURADO,
            border_width=1, corner_radius=10, height=160
        )
        self.scroll_pastas.pack(fill="x", padx=35, pady=(0, 18))

        self.btn_csv = ctk.CTkButton(
            self, text="2. Exportar Backup da Lista (.csv)",
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#1E282D", hover_color="#2A383F",
            border_color="#463714", border_width=1,
            text_color=COR_TEXTO, height=38, corner_radius=8,
            state="disabled", command=self.exportar_csv
        )
        self.btn_csv.pack(fill="x", padx=35, pady=(0, 10))

        self.btn_apagar = ctk.CTkButton(
            self, text="3. Remover Amigos Fora das Pastas",
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=COR_VERMELHO, hover_color=COR_VERMELHO_HOVER,
            text_color="#FFFFFF", height=40, corner_radius=8,
            state="disabled", command=self.limpar_amigos
        )
        self.btn_apagar.pack(fill="x", padx=35)

        self.lbl_creditos = ctk.CTkLabel(
            self,
            text="✦ Desenvolvido por FERRARI & Riuzaki ✦",
            font=ctk.CTkFont(family="Trebuchet MS", size=12, weight="bold"),
            text_color=COR_DOURADO
        )
        self.lbl_creditos.pack(side="bottom", pady=12)

    def carregar_dados(self):
        try:
            self.base_url, self.headers = conectar_lcu()
            r_grupos = requests.get(f"{self.base_url}/lol-chat/v1/friend-groups", headers=self.headers, verify=False).json()
            self.amigos_cache = requests.get(f"{self.base_url}/lol-chat/v1/friends", headers=self.headers, verify=False).json()

            for widget in self.scroll_pastas.winfo_children():
                widget.destroy()
            self.pastas.clear()
            self.vars_pastas.clear()

            for g in r_grupos:
                nome_original = g['name']
                nome_exibicao = "Geral (Sem pasta)" if nome_original == "**Default" else nome_original
                gid = g['id']
                self.pastas[gid] = nome_exibicao
                var = ctk.BooleanVar()
                self.vars_pastas[gid] = var
                chk = ctk.CTkCheckBox(
                    self.scroll_pastas, text=nome_exibicao, variable=var,
                    text_color=COR_TEXTO, fg_color=COR_DOURADO,
                    hover_color=COR_DOURADO_HOVER, checkmark_color="#091428",
                    font=ctk.CTkFont(size=13)
                )
                chk.pack(fill="x", padx=10, pady=6)

            self.lbl_status.configure(
                text=f"Conectado! {len(self.amigos_cache)} amigos e {len(self.pastas)} pastas encontrados.",
                text_color="#0AC8B9"
            )
            self.btn_csv.configure(state="normal")
            self.btn_apagar.configure(state="normal")
        except Exception:
            messagebox.showerror("Cliente não encontrado", "Abra o League of Legends e faça login na sua conta primeiro.")

    def exportar_csv(self):
        if not self.amigos_cache:
            return
        caminho = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("Arquivo CSV", "*.csv")],
            initialfile="backup_amigos_lol.csv",
            title="Salvar backup da lista de amigos"
        )
        if not caminho:
            return

        with open(caminho, mode="w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow(["Nome", "Tag", "Riot ID Completo", "Pasta", "Nota"])
            for amigo in self.amigos_cache:
                nome = amigo.get("gameName") or amigo.get("name") or ""
                tag = amigo.get("gameTag") or ""
                riot_id = f"{nome}#{tag}" if tag else nome
                pasta = self.pastas.get(amigo.get("groupId"), "Sem pasta")
                nota = amigo.get("note", "")
                writer.writerow([nome, tag, riot_id, pasta, nota])

        messagebox.showinfo("Backup Salvo", f"Lista com {len(self.amigos_cache)} amigos salva com sucesso!")

    def limpar_amigos(self):
        ids_protegidos = {gid for gid, var in self.vars_pastas.items() if var.get()}
        nomes_protegidos = [self.pastas[gid] for gid in ids_protegidos]

        if nomes_protegidos:
            aviso = "Apagar TODOS os amigos, EXCETO os das pastas:\n- " + "\n- ".join(nomes_protegidos)
        else:
            aviso = "NENHUMA pasta foi marcada! Isso vai apagar TODOS os seus amigos. Continuar?"

        if not messagebox.askyesno("Confirmar Limpeza", aviso):
            return

        amigos = requests.get(f"{self.base_url}/lol-chat/v1/friends", headers=self.headers, verify=False).json()
        removidos = 0

        for amigo in amigos:
            if amigo.get("groupId") not in ids_protegidos:
                requests.delete(f"{self.base_url}/lol-chat/v1/friends/{amigo['id']}", headers=self.headers, verify=False)
                removidos += 1

        messagebox.showinfo("Concluído", f"{removidos} amigos foram removidos!")
        self.carregar_dados()

if __name__ == "__main__":
    app = AppCleaner()
    app.mainloop()
