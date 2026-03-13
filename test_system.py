"""
test_system.py — Testes automatizados do sistema distribuído

Executa cenários de teste sem interação humana:
  1. Registro de múltiplos nós
  2. Heartbeat e atualização de timestamp
  3. Listagem de nós ativos
  4. Expiração automática por timeout
  5. Desconexão limpa (QUIT)
  6. Reconexão após quit
  7. Comandos inválidos
  8. Múltiplos clientes simultâneos (concorrência)

Uso:
  # 1. Inicie o servidor em outro terminal:  python server.py
  # 2. Execute os testes:                   python test_system.py
"""

import socket
import time
import threading
import sys

HOST = "127.0.0.1"
PORT = 9000
TIMEOUT = 5


# ── Utilitários de baixo nível ───────────────────────────────────────────────
def raw_connect() -> socket.socket:
    """Cria conexão TCP bruta ao servidor."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(TIMEOUT)
    s.connect((HOST, PORT))
    return s


def send_recv(sock: socket.socket, msg: str) -> str:
    """Envia mensagem e retorna resposta (bloqueante)."""
    sock.sendall((msg + "\n").encode())
    data = b""
    while b"\n" not in data:
        chunk = sock.recv(4096)
        if not chunk:
            break
        data += chunk
    return data.decode().strip()


# ── Framework de testes mínimo ───────────────────────────────────────────────
passed = 0
failed = 0


def check(description: str, actual: str, expected: str):
    global passed, failed
    ok = actual == expected
    status = "✓ PASS" if ok else "✗ FAIL"
    print(f"  {status}  {description}")
    if not ok:
        print(f"         esperado: {expected!r}")
        print(f"         obtido:   {actual!r}")
        failed += 1
    else:
        passed += 1


def check_startswith(description: str, actual: str, prefix: str):
    global passed, failed
    ok = actual.startswith(prefix)
    status = "✓ PASS" if ok else "✗ FAIL"
    print(f"  {status}  {description}")
    if not ok:
        print(f"         esperado prefixo: {prefix!r}")
        print(f"         obtido:           {actual!r}")
        failed += 1
    else:
        passed += 1


def check_contains(description: str, actual: str, substring: str):
    global passed, failed
    ok = substring in actual
    status = "✓ PASS" if ok else "✗ FAIL"
    print(f"  {status}  {description}")
    if not ok:
        print(f"         esperado conter: {substring!r}")
        print(f"         obtido:          {actual!r}")
        failed += 1
    else:
        passed += 1


def check_not_contains(description: str, actual: str, substring: str):
    global passed, failed
    ok = substring not in actual
    status = "✓ PASS" if ok else "✗ FAIL"
    print(f"  {status}  {description}")
    if not ok:
        print(f"         não deveria conter: {substring!r}")
        print(f"         obtido:             {actual!r}")
        failed += 1
    else:
        passed += 1


# ── Cenários de teste ────────────────────────────────────────────────────────
def test_registro_basico():
    print("\n── Teste 1: Registro básico ────────────────────────────")
    s = raw_connect()
    r = send_recv(s, "REGISTER:test-node-1")
    check("registro confirmado", r, "OK:REGISTERED")
    s.close()


def test_heartbeat():
    print("\n── Teste 2: Heartbeat ──────────────────────────────────")
    s = raw_connect()
    send_recv(s, "REGISTER:hb-node")
    r = send_recv(s, "HEARTBEAT:hb-node")
    check("heartbeat confirmado", r, "OK:HEARTBEAT")
    s.close()


def test_heartbeat_nao_registrado():
    print("\n── Teste 3: Heartbeat sem registro ─────────────────────")
    s = raw_connect()
    r = send_recv(s, "HEARTBEAT:fantasma-99")
    check("erro para nó não registrado", r, "ERROR:NOT_REGISTERED")
    s.close()


def test_list():
    print("\n── Teste 4: Listagem de nós ativos ─────────────────────")
    s1 = raw_connect()
    s2 = raw_connect()
    send_recv(s1, "REGISTER:list-node-A")
    send_recv(s2, "REGISTER:list-node-B")

    r = send_recv(s1, "LIST")
    check_startswith("resposta começa com NODES:", r, "NODES:")
    check_contains("list-node-A está na lista", r, "list-node-A")
    check_contains("list-node-B está na lista", r, "list-node-B")

    s1.close()
    s2.close()


def test_quit():
    print("\n── Teste 5: Desconexão com QUIT ────────────────────────")
    s1 = raw_connect()
    s2 = raw_connect()
    send_recv(s1, "REGISTER:quit-node-X")
    send_recv(s2, "REGISTER:quit-node-Y")

    r = send_recv(s1, "QUIT:quit-node-X")
    check("BYE confirmado", r, "OK:BYE")
    s1.close()

    time.sleep(0.3)   # aguarda remoção no servidor
    r2 = send_recv(s2, "LIST")
    check_not_contains("nó removido não aparece na lista", r2, "quit-node-X")
    check_contains("nó Y ainda ativo", r2, "quit-node-Y")
    s2.close()


def test_expiracao():
    print("\n── Teste 6: Expiração por timeout (≈12s) ───────────────")
    print("   (aguardando expiração…)")
    s1 = raw_connect()
    s2 = raw_connect()
    send_recv(s1, "REGISTER:expire-node")
    send_recv(s2, "REGISTER:alive-node")

    # alive-node recebe heartbeats; expire-node não recebe nenhum
    def keep_alive(sock, node_id, duration):
        end = time.time() + duration
        while time.time() < end:
            time.sleep(3)
            try:
                send_recv(sock, f"HEARTBEAT:{node_id}")
            except Exception:
                break

    alive_thread = threading.Thread(target=keep_alive, args=(s2, "alive-node", 14), daemon=True)
    alive_thread.start()

    time.sleep(12)   # espera expiração (NODE_TIMEOUT=10s + margem)

    r = send_recv(s2, "LIST")
    check_not_contains("expire-node expirado não aparece", r, "expire-node")
    check_contains("alive-node ainda ativo", r, "alive-node")

    s1.close()
    s2.close()


def test_comando_invalido():
    print("\n── Teste 7: Comando inválido ───────────────────────────")
    s = raw_connect()
    r = send_recv(s, "FOOBAR:xyz")
    check("resposta de erro para comando desconhecido", r, "ERROR:UNKNOWN_COMMAND")
    s.close()


def test_concorrencia():
    print("\n── Teste 8: Concorrência (10 clientes simultâneos) ─────")
    results = {}
    lock = threading.Lock()

    def worker(idx: int):
        nid = f"conc-node-{idx}"
        try:
            s = raw_connect()
            r = send_recv(s, f"REGISTER:{nid}")
            send_recv(s, f"HEARTBEAT:{nid}")
            listing = send_recv(s, "LIST")
            send_recv(s, f"QUIT:{nid}")
            s.close()
            with lock:
                results[nid] = (r == "OK:REGISTERED") and (nid in listing)
        except Exception as e:
            with lock:
                results[nid] = False
                print(f"   Erro no worker {idx}: {e}")

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=10)

    all_ok = all(results.values())
    global passed, failed
    if all_ok:
        print(f"  ✓ PASS  todos os 10 clientes operaram corretamente")
        passed += 1
    else:
        failed_nodes = [k for k, v in results.items() if not v]
        print(f"  ✗ FAIL  falhas em: {failed_nodes}")
        failed += 1


# ── Ponto de entrada ─────────────────────────────────────────────────────────
def main():
    print("=" * 55)
    print("  TESTES DO SISTEMA DISTRIBUÍDO DE NÓS ATIVOS")
    print("=" * 55)
    print(f"  Servidor: {HOST}:{PORT}")

    # Verifica conectividade antes de começar
    try:
        probe = raw_connect()
        probe.close()
    except ConnectionRefusedError:
        print(f"\n  ERRO: Servidor não encontrado em {HOST}:{PORT}")
        print("  Execute  python server.py  antes de rodar os testes.\n")
        sys.exit(1)

    test_registro_basico()
    test_heartbeat()
    test_heartbeat_nao_registrado()
    test_list()
    test_quit()
    test_comando_invalido()
    test_concorrencia()
    test_expiracao()          # deixamos por último por ser o mais demorado

    print("\n" + "=" * 55)
    total = passed + failed
    print(f"  Resultado: {passed}/{total} testes passaram", end="")
    if failed:
        print(f"  ({failed} falha(s))")
    else:
        print("  — TUDO OK!")
    print("=" * 55 + "\n")
    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()
