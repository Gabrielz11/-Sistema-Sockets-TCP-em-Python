"""
client.py — Nó Cliente do Sistema Distribuído de Nós Ativos

Uso:
  python client.py --id <node_id> [--host HOST] [--port PORT]
                   [--heartbeat SECONDS] [--no-auto-heartbeat]

Exemplos:
  python client.py --id node-A
  python client.py --id node-B --host 192.168.1.10 --port 9000
  python client.py --id node-C --heartbeat 3

Modo interativo (após conexão):
  list    → lista nós ativos
  hb      → envia heartbeat manual
  quit    → desconecta e sai
  help    → exibe comandos disponíveis
"""

import socket
import threading
import time
import argparse
import logging
import sys

# ── Configurações padrão ─────────────────────────────────────────────────────
DEFAULT_HOST      = "127.0.0.1"
DEFAULT_PORT      = 9000
DEFAULT_HB_SECS   = 5          # intervalo de heartbeat automático
BUFFER_SIZE       = 4096
CONNECT_TIMEOUT   = 5          # segundos para tentar conexão

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s %(message)s",
    datefmt="%H:%M:%S",
)


class NodeClient:
    """
    Representa um nó distribuído.

    Responsabilidades:
      - Conectar-se ao servidor via TCP.
      - Registrar-se com um node_id único.
      - Enviar heartbeats automáticos em background.
      - Expor interface interativa para consultas manuais.
      - Desconectar-se de forma limpa.
    """

    def __init__(self, node_id: str, host: str, port: int, hb_interval: float):
        self.node_id    = node_id
        self.host       = host
        self.port       = port
        self.hb_interval = hb_interval
        self.sock: socket.socket | None = None
        self._lock      = threading.Lock()     # garante envios atômicos
        self._running   = False
        self.log        = logging.getLogger(node_id)

    # ── Conexão ───────────────────────────────────────────────────────────────
    def connect(self) -> bool:
        """Abre socket TCP e conecta ao servidor. Retorna True em sucesso."""
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.settimeout(CONNECT_TIMEOUT)
            self.sock.connect((self.host, self.port))
            self.sock.settimeout(None)          # modo bloqueante após conexão
            self._running = True
            self.log.info("Conectado a %s:%s", self.host, self.port)
            return True
        except (ConnectionRefusedError, socket.timeout) as exc:
            self.log.error("Falha ao conectar: %s", exc)
            return False

    # ── Protocolo ─────────────────────────────────────────────────────────────
    # Atender requisitos onde existe mensagens entre processos
    def _send(self, message: str) -> str | None:
        """
        Envia uma mensagem ao servidor e aguarda a resposta.
        Retorna a resposta como string ou None em caso de erro.
        """
        if not self.sock:
            return None
        try:
            with self._lock:
                # Atender requisitos Serialização de dados
                self.sock.sendall((message + "\n").encode("utf-8"))
                data = b""
                # Atender requisitos lê até encontrar '\n' (fim de mensagem do servidor)
                while b"\n" not in data:
                    chunk = self.sock.recv(BUFFER_SIZE)
                    if not chunk:
                        return None
                    data += chunk
            return data.decode("utf-8").strip()
        except (OSError, BrokenPipeError) as exc:
            self.log.error("Erro de comunicação: %s", exc)
            return None
    # Registro do cliente no servidor
    def register(self) -> bool:
        """Envia REGISTER e verifica confirmação."""
        resp = self._send(f"REGISTER:{self.node_id}")
        if resp == "OK:REGISTERED":
            self.log.info("Registrado com sucesso.")
            return True
        self.log.error("Falha no registro: %s", resp)
        return False

    def heartbeat(self) -> bool:
        """Envia HEARTBEAT. Retorna True se confirmado."""
        resp = self._send(f"HEARTBEAT:{self.node_id}")
        ok = resp == "OK:HEARTBEAT"
        if not ok:
            self.log.warning("Heartbeat não confirmado: %s", resp)
        return ok
    # Registro do LIST atendendo requisitos
    def list_nodes(self) -> list[str]:
        """Envia LIST e retorna lista de nós ativos."""
        resp = self._send("LIST")
        if resp and resp.startswith("NODES:"):
            raw = resp[len("NODES:"):]
            return [n for n in raw.split(",") if n]
        self.log.warning("Resposta inesperada para LIST: %s", resp)
        return []
    # Registro do QUIT atendendo requisitos
    def quit(self):
        """Envia QUIT e fecha o socket."""
        if self.sock:
            self._send(f"QUIT:{self.node_id}")
            self._running = False
            self.sock.close()
            self.sock = None
            self.log.info("Desconectado.")
    
    # ── Heartbeat automático ──────────────────────────────────────────────────
    def _heartbeat_loop(self):
        """Thread daemon que envia heartbeats em intervalos regulares."""
        while self._running:
            time.sleep(self.hb_interval)
            if not self._running:
                break
            if not self.heartbeat():
                self.log.warning("Heartbeat falhou — encerrando thread.")
                break
        self.log.debug("Thread de heartbeat encerrada.")

    def start_heartbeat_thread(self):
        t = threading.Thread(target=self._heartbeat_loop, daemon=True)
        t.start()
        self.log.info("Heartbeat automático iniciado (intervalo: %ss)", self.hb_interval)

    # ── Interface interativa ──────────────────────────────────────────────────
    def interactive_loop(self):
        """Loop de entrada do usuário no terminal."""
        print("\nComandos disponíveis:")
        print("  list  → lista nós ativos")
        print("  hb    → envia heartbeat manual")
        print("  quit  → desconecta e encerra")
        print("  help  → exibe esta ajuda\n")

        while self._running:
            try:
                cmd = input(f"[{self.node_id}] > ").strip().lower()
            except (EOFError, KeyboardInterrupt):
                print()
                break

            if cmd == "list":
                nodes = self.list_nodes()
                if nodes:
                    print("Nós ativos:", ", ".join(nodes))
                else:
                    print("Nenhum nó ativo no momento.")

            elif cmd == "hb":
                ok = self.heartbeat()
                print("Heartbeat enviado." if ok else "Falha no heartbeat.")

            elif cmd == "quit":
                break

            elif cmd == "help":
                print("  list | hb | quit | help")

            elif cmd == "":
                continue

            else:
                print(f"Comando desconhecido: '{cmd}'. Digite 'help'.")

        self.quit()


# ── CLI ──────────────────────────────────────────────────────────────────────
def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Cliente de nó distribuído",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--id",        required=True,             help="Identificador único do nó")
    parser.add_argument("--host",      default=DEFAULT_HOST,      help="Endereço do servidor")
    parser.add_argument("--port",      default=DEFAULT_PORT, type=int, help="Porta do servidor")
    parser.add_argument("--heartbeat", default=DEFAULT_HB_SECS, type=float,
                        help="Intervalo de heartbeat automático (segundos)")
    parser.add_argument("--no-auto-heartbeat", action="store_true",
                        help="Desativa o heartbeat automático")
    return parser.parse_args()


def main():
    args = parse_args()
    client = NodeClient(args.id, args.host, args.port, args.heartbeat)

    if not client.connect():
        sys.exit(1)

    if not client.register():
        client.quit()
        sys.exit(1)

    if not args.no_auto_heartbeat:
        client.start_heartbeat_thread()

    client.interactive_loop()


if __name__ == "__main__":
    main()
