# ==========================================
# IMPORTACOES
# ==========================================

import matplotlib
matplotlib.use("TkAgg")

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.ticker as ticker

import tkinter as tk
from tkinter import ttk, messagebox

import serial
import time
from collections import deque

# ==========================================
# CONFIGURACOES
# ==========================================

PORTA = "COM5"            # Porta padrao do ESP32
BAUDRATE = 921600         # Velocidade serial

JANELA = 100              # Numero de pontos exibidos
INTERVALO = 20            # Atualizacao da interface em ms

CORRENTE_Y_MIN = -0.2     # Limite inferior do eixo Y da corrente (A)
CORRENTE_Y_MAX = 0.2      # Limite superior do eixo Y da corrente (A)
PASSO_CORRENTE_Y = 0.05   # Divisao do eixo Y da corrente (A)

PASSO_TENSAO_Y = 50       # Divisao do eixo Y da tensao (V)


class MonitorEnergiaApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Monitoramento de Energia - ESP32")
        self.root.geometry("1280x920")
        self.root.configure(bg="#f0f2f5")

        self.esp32 = None
        self.conectado = False
        self.pausado = False
        self.inicio = time.perf_counter()

        # Buffers dos 7 sinais enviados pelo ESP32
        self.tempo = deque(maxlen=JANELA)
        self.corrente = deque(maxlen=JANELA)
        self.irms_hist = deque(maxlen=JANELA)
        self.tensao = deque(maxlen=JANELA)
        self.vrms_hist = deque(maxlen=JANELA)
        self.pot_inst = deque(maxlen=JANELA)
        self.pot_ativa_hist = deque(maxlen=JANELA)
        self.energia_wh_hist = deque(maxlen=JANELA)

        self.var_porta = tk.StringVar(value=PORTA)
        self.var_status = tk.StringVar(value="Desconectado")

        self._construir_interface()
        self._configurar_graficos()

        # Tenta conectar automaticamente ao abrir
        self.conectar_serial()

        # Inicia loop de atualizacao
        self.root.protocol("WM_DELETE_WINDOW", self.ao_fechar)
        self.root.after(INTERVALO, self.atualizar)

    def _construir_interface(self):
        # --- Barra Superior de Controle ---
        frame_topo = tk.Frame(self.root, bg="#1e293b", padx=12, pady=8)
        frame_topo.pack(fill=tk.X)

        tk.Label(
            frame_topo, text="Porta:", fg="white", bg="#1e293b", font=("Segoe UI", 10, "bold")
        ).pack(side=tk.LEFT, padx=(0, 5))

        entry_porta = ttk.Entry(frame_topo, textvariable=self.var_porta, width=10)
        entry_porta.pack(side=tk.LEFT, padx=(0, 8))

        self.btn_conectar = ttk.Button(
            frame_topo, text="Conectar", command=self.alternar_conexao
        )
        self.btn_conectar.pack(side=tk.LEFT, padx=4)

        self.btn_pausar = ttk.Button(
            frame_topo, text="Pausar", command=self.alternar_pausa
        )
        self.btn_pausar.pack(side=tk.LEFT, padx=4)

        ttk.Button(
            frame_topo, text="Limpar Graficos", command=self.limpar_dados
        ).pack(side=tk.LEFT, padx=4)

        self.lbl_status = tk.Label(
            frame_topo,
            textvariable=self.var_status,
            fg="#f87171",
            bg="#1e293b",
            font=("Segoe UI", 10, "bold")
        )
        self.lbl_status.pack(side=tk.RIGHT, padx=8)

        # --- Area dos Graficos (ocupando toda a tela abaixo da barra) ---
        frame_grafico = tk.Frame(self.root, bg="white", padx=8, pady=6)
        frame_grafico.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Criamos 4 subplots (agora com 4 linhas: Corrente, Tensao, Potencia e Energia)
        self.fig = Figure(figsize=(12, 10), dpi=100)
        self.ax1, self.ax2, self.ax3, self.ax4 = self.fig.subplots(4, 1, sharex=True)

        self.canvas = FigureCanvasTkAgg(self.fig, master=frame_grafico)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def _configurar_graficos(self):
        # 1. Grafico de Corrente (Instantanea + RMS)
        self.linha_corrente, = self.ax1.plot(
            [], [], color="#2563eb", linewidth=1.3, label="Corrente Inst.: 0.0000 A"
        )
        self.linha_irms, = self.ax1.plot(
            [], [], color="#0284c7", linewidth=1.8, linestyle="--", label="Corrente RMS: 0.0000 A"
        )
        self.ax1.set_title("Corrente (Sensor Hall)", fontsize=10, fontweight="bold")
        self.ax1.set_ylabel("Corrente (A)")
        self.ax1.set_ylim(CORRENTE_Y_MIN, CORRENTE_Y_MAX)
        self.ax1.yaxis.set_major_locator(ticker.MultipleLocator(PASSO_CORRENTE_Y))
        self.ax1.grid(True, linestyle="--", linewidth=0.6, alpha=0.5)
        self.leg1 = self.ax1.legend(loc="upper right", framealpha=0.92, fontsize=9)

        # 2. Grafico de Tensao (Instantanea + RMS)
        self.linha_tensao, = self.ax2.plot(
            [], [], color="#dc2626", linewidth=1.3, label="Tensao Inst.: 0.00 V"
        )
        self.linha_vrms, = self.ax2.plot(
            [], [], color="#d97706", linewidth=1.8, linestyle="--", label="Tensao RMS: 0.00 V"
        )
        self.ax2.set_title("Tensao da Lampada", fontsize=10, fontweight="bold")
        self.ax2.set_ylabel("Tensao (V)")
        self.ax2.yaxis.set_major_locator(ticker.MultipleLocator(PASSO_TENSAO_Y))
        self.ax2.grid(True, linestyle="--", linewidth=0.6, alpha=0.5)
        self.leg2 = self.ax2.legend(loc="upper right", framealpha=0.92, fontsize=9)

        # 3. Grafico de Potencia (Instantanea + Ativa)
        self.linha_pinst, = self.ax3.plot(
            [], [], color="#7c3aed", linewidth=1.1, alpha=0.8, label="Potencia Inst.: 0.00 W"
        )
        self.linha_pativa, = self.ax3.plot(
            [], [], color="#16a34a", linewidth=1.8, linestyle="--", label="Potencia Ativa: 0.00 W"
        )
        self.ax3.set_title("Potencia Eletrica", fontsize=10, fontweight="bold")
        self.ax3.set_ylabel("Potencia (W)")
        self.ax3.grid(True, linestyle="--", linewidth=0.6, alpha=0.5)
        self.leg3 = self.ax3.legend(loc="upper right", framealpha=0.92, fontsize=9)

        # 4. Grafico de Energia Acumulada (Wh)
        self.linha_energia, = self.ax4.plot(
            [], [], color="#db2777", linewidth=2.0, label="Energia Acumulada: 0.000000 Wh"
        )
        self.ax4.set_title("Energia Acumulada", fontsize=10, fontweight="bold")
        self.ax4.set_ylabel("Energia (Wh)")
        self.ax4.set_xlabel("Tempo (s)")
        self.ax4.grid(True, linestyle="--", linewidth=0.6, alpha=0.5)
        self.leg4 = self.ax4.legend(loc="upper right", framealpha=0.92, fontsize=9)

        self.fig.tight_layout()

    def conectar_serial(self):
        porta = self.var_porta.get().strip()
        try:
            self.esp32 = serial.Serial(port=porta, baudrate=BAUDRATE, timeout=0.01)
            time.sleep(1.5)
            self.esp32.reset_input_buffer()
            self.conectado = True
            self.inicio = time.perf_counter()
            self.var_status.set(f"Conectado ({porta} @ {BAUDRATE})")
            self.lbl_status.config(fg="#4ade80")
            self.btn_conectar.config(text="Desconectar")
        except serial.SerialException as erro:
            self.conectado = False
            self.var_status.set("Desconectado")
            self.lbl_status.config(fg="#f87171")
            self.btn_conectar.config(text="Conectar")
            messagebox.showerror("Erro de Conexao", f"Nao foi possivel abrir {porta}:\n{erro}")

    def desconectar_serial(self):
        if self.esp32 and self.esp32.is_open:
            self.esp32.close()
        self.conectado = False
        self.var_status.set("Desconectado")
        self.lbl_status.config(fg="#f87171")
        self.btn_conectar.config(text="Conectar")

    def alternar_conexao(self):
        if self.conectado:
            self.desconectar_serial()
        else:
            self.conectar_serial()

    def alternar_pausa(self):
        self.pausado = not self.pausado
        self.btn_pausar.config(text="Retomar" if self.pausado else "Pausar")

    def limpar_dados(self):
        self.tempo.clear()
        self.corrente.clear()
        self.irms_hist.clear()
        self.tensao.clear()
        self.vrms_hist.clear()
        self.pot_inst.clear()
        self.pot_ativa_hist.clear()
        self.energia_wh_hist.clear()
        self.inicio = time.perf_counter()

        for linha in (
            self.linha_corrente,
            self.linha_irms,
            self.linha_tensao,
            self.linha_vrms,
            self.linha_pinst,
            self.linha_pativa,
            self.linha_energia,
        ):
            linha.set_data([], [])

        self.canvas.draw_idle()

    def atualizar(self):
        if self.conectado and self.esp32 and self.esp32.is_open:
            ultimo_pacote = None

            while self.esp32.in_waiting:
                try:
                    leitura = self.esp32.readline().decode("utf-8", errors="ignore").strip()
                    if not leitura:
                        continue

                    dados = leitura.split(",")
                    if len(dados) != 7:  # Agora sao 7 campos recebidos
                        continue

                    val_i = float(dados[0])
                    val_v = float(dados[1])
                    val_vrms = float(dados[2])
                    val_irms = float(dados[3])
                    val_pinst = float(dados[4])
                    val_pativa = float(dados[5])
                    val_enwh = float(dados[6])

                    ultimo_pacote = (val_i, val_v, val_vrms, val_irms, val_pinst, val_pativa, val_enwh)

                    if not self.pausado:
                        t = time.perf_counter() - self.inicio
                        self.tempo.append(t)
                        self.corrente.append(val_i)
                        self.irms_hist.append(val_irms)
                        self.tensao.append(val_v)
                        self.vrms_hist.append(val_vrms)
                        self.pot_inst.append(val_pinst)
                        self.pot_ativa_hist.append(val_pativa)
                        self.energia_wh_hist.append(val_enwh)

                except (ValueError, IndexError):
                    continue
                except serial.SerialException:
                    self.desconectar_serial()
                    break

            if ultimo_pacote and not self.pausado and len(self.tempo) > 1:
                val_i, val_v, val_vrms, val_irms, val_pinst, val_pativa, val_enwh = ultimo_pacote

                tempo_plot = [valor - self.tempo[0] for valor in self.tempo]
                tempo_total = tempo_plot[-1]

                # Atualiza as curvas
                self.linha_corrente.set_data(tempo_plot, self.corrente)
                self.linha_irms.set_data(tempo_plot, self.irms_hist)

                self.linha_tensao.set_data(tempo_plot, self.tensao)
                self.linha_vrms.set_data(tempo_plot, self.vrms_hist)

                self.linha_pinst.set_data(tempo_plot, self.pot_inst)
                self.linha_pativa.set_data(tempo_plot, self.pot_ativa_hist)

                self.linha_energia.set_data(tempo_plot, self.energia_wh_hist)

                # Atualiza os valores numericos nas legendas de cada grafico
                self.leg1.get_texts()[0].set_text(f"Corrente Inst.: {val_i:.4f} A")
                self.leg1.get_texts()[1].set_text(f"Corrente RMS: {val_irms:.4f} A")

                self.leg2.get_texts()[0].set_text(f"Tensao Inst.: {val_v:.2f} V")
                self.leg2.get_texts()[1].set_text(f"Tensao RMS: {val_vrms:.2f} V")

                self.leg3.get_texts()[0].set_text(f"Potencia Inst.: {val_pinst:.2f} W")
                self.leg3.get_texts()[1].set_text(f"Potencia Ativa: {val_pativa:.2f} W")

                self.leg4.get_texts()[0].set_text(f"Energia Acumulada: {val_enwh:.6f} Wh")

                # Ajusta limites dos eixos
                self.ax1.set_xlim(0, tempo_total)
                self.ax1.set_ylim(CORRENTE_Y_MIN, CORRENTE_Y_MAX)

                self.ax2.relim()
                self.ax2.autoscale_view(scalex=False, scaley=True)

                self.ax3.relim()
                self.ax3.autoscale_view(scalex=False, scaley=True)

                self.ax4.relim()
                self.ax4.autoscale_view(scalex=False, scaley=True)

                self.canvas.draw_idle()

        self.root.after(INTERVALO, self.atualizar)

    def ao_fechar(self):
        self.desconectar_serial()
        self.root.destroy()


# ==========================================
# EXECUCAO
# ==========================================

if __name__ == "__main__":
    root = tk.Tk()
    app = MonitorEnergiaApp(root)
    root.mainloop()
