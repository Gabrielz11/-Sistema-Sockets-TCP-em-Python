# Utilizando python 3.13.9
# Utilizando apenas bibliotecas padrão
import socket
import threading
import time
import logging

# ── Configurações ────────────────────────────────────────────────────────────
HOST           = "0.0.0.0"   # aceita conexões em todas as interfaces
PORT           = 9000
NODE_TIMEOUT   = 10          # segundos sem heartbeat → nó expirado
CLEANUP_INTERVAL = 5         # intervalo da varredura de expiração (segundos)
BUFFER_SIZE    = 4096

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [SERVER] %(levelname)s %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)


# ── Registro de nós ──────────────────────────────────────────────────────────
# Estrutura: { node_id: {"last_seen": float, "addr": (ip, port)} }
# Aqui é a estrutura de dados em memória.
nodes: dict[str, dict] = {}
# Proteção concorrente.
nodes_lock = threading.Lock()

# Aqui é onde o nó é registrado.
def register_node(node_id: str, addr: tuple) -> str:
    """Registra ou re-registra um nó; retorna mensagem de resposta."""
    with nodes_lock:
        nodes[node_id] = {"last_seen": time.time(), "addr": addr}
    log.info("Nó registrado: %s (%s:%s)", node_id, *addr)
    return "OK:REGISTERED"


def heartbeat_node(node_id: str) -> str:
    """Atualiza timestamp; retorna erro se o nó não estiver registrado."""
    with nodes_lock:
        if node_id not in nodes:
            return "ERROR:NOT_REGISTERED"
        nodes[node_id]["last_seen"] = time.time()
    log.debug("Heartbeat: %s", node_id)
    return "OK:HEARTBEAT"


def list_nodes() -> str:
    """Retorna lista de nós ativos (dentro do timeout)."""
    now = time.time()
    with nodes_lock:
        active = [nid for nid, info in nodes.items()
                  if now - info["last_seen"] <= NODE_TIMEOUT]
    return "NODES:" + ",".join(active)


def quit_node(node_id: str) -> str:
    """Remove nó da memória."""
    with nodes_lock:
        nodes.pop(node_id, None)
    log.info("Nó desconectado: %s", node_id)
    return "OK:BYE"


# ── Expiração periódica ──────────────────────────────────────────────────────
# Aqui trabalha a robustez do projeto, garantindo que nós inativos sejam removidos.
def cleanup_expired_nodes():
    """Thread daemon que remove nós expirados periodicamente."""
    while True:
        time.sleep(CLEANUP_INTERVAL)
        now = time.time()
        with nodes_lock:
            expired = [nid for nid, info in nodes.items()
                       if now - info["last_seen"] > NODE_TIMEOUT]
            for nid in expired:
                del nodes[nid]
                log.info("Nó expirado removido: %s", nid)


# ── Handler de cliente ───────────────────────────────────────────────────────
# Atender requisitos onde existe mensagens entre processos
def handle_client(conn: socket.socket, addr: tuple):
    """Processa mensagens de um único cliente numa thread dedicada."""
    log.info("Nova conexão: %s:%s", *addr)
    buffer = ""
    try:
        while True:
            chunk = conn.recv(BUFFER_SIZE)
            if not chunk:
                break                          # cliente fechou a conexão
            # Atender requisitos deserialização de dados
            buffer += chunk.decode("utf-8")

            # Atender requisitos processa todas as mensagens completas (delimitadas por '\n')
            # Garante que o servidor processe todas as mensagens completas, mesmo que cheguem em pedaços.
            # Aqui é onde a magia do TCP acontece. Por ser fluxo de bytes, precisamos garantir que cada mensagem seja completa.
            # O \n é o delimitador de mensagens, garantindo que o servidor processe todas as mensagens completas.
            # Fragmentação, Coalescing (Colagem).
            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)
                line = line.strip()
                if not line:
                    continue

                response = process_command(line, addr)
                conn.sendall((response + "\n").encode("utf-8"))

                if response == "OK:BYE":
                    return                     # encerra a conexão normalmente

    except (ConnectionResetError, BrokenPipeError):
        log.warning("Conexão perdida: %s:%s", *addr)
    except Exception as exc:
        log.error("Erro no cliente %s:%s — %s", *addr, exc)
    finally:
        conn.close()
        log.info("Conexão encerrada: %s:%s", *addr)

# Aqui é onde entra a parte de Erros e Comandos
def process_command(line: str, addr: tuple) -> str:
    """Parseia e despacha um comando; retorna a resposta adequada."""
    if line == "LIST":
        return list_nodes()

    if ":" in line:
        cmd, _, payload = line.partition(":")
        cmd = cmd.upper()

        if cmd == "REGISTER":
            return register_node(payload, addr) if payload else "ERROR:MISSING_NODE_ID"

        if cmd == "HEARTBEAT":
            return heartbeat_node(payload) if payload else "ERROR:MISSING_NODE_ID"

        if cmd == "QUIT":
            return quit_node(payload) if payload else "ERROR:MISSING_NODE_ID"

    log.warning("Comando desconhecido: %r", line)
    return "ERROR:UNKNOWN_COMMAND"


# ── Ponto de entrada ─────────────────────────────────────────────────────────
def main():
    # Inicia thread de limpeza de nós expirados
    cleaner = threading.Thread(target=cleanup_expired_nodes, daemon=True)
    cleaner.start()
    # Atender requisitos somente usar sockets
    server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_sock.bind((HOST, PORT))
    server_sock.listen()
    log.info("Servidor escutando em %s:%s", HOST, PORT)
    log.info("Timeout de nós: %ss | Limpeza a cada: %ss", NODE_TIMEOUT, CLEANUP_INTERVAL)

    try:
        while True:
            conn, addr = server_sock.accept()
            # Atender requisitos onde cada conexão de 
            # cliente é tratada em uma thread separada - concorrência básica
            t = threading.Thread(target=handle_client, args=(conn, addr), daemon=True)
            t.start()
    except KeyboardInterrupt:
        log.info("Servidor encerrado pelo operador.")
    finally:
        server_sock.close()


if __name__ == "__main__":
    main()
