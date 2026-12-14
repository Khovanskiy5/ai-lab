import { onBeforeUnmount, onMounted } from "vue";

import type { Signal } from "../../../contracts/trace";
import type { Send, State } from "./state";

const RETRY = 1500;
function reset(state: State): void {
    state.lab_pending.value = false;
    state.lab_signal.value = undefined;
    state.geometry_signal.value = undefined;
    state.study_results.value = {};
    state.lab_error.value = "";
    state.live_studies.value = false;
    state.connected.value = false;
    state.reference.value = undefined;
    state.run.value = undefined;

    state.busy.value = false;
    state.paused.value = false;
    state.stopping.value = false;
    state.status.value = "Нет связи с моделью · переподключение…";
}
function open(handle: (event: Signal) => void): WebSocket {
    const socket = new WebSocket("ws://127.0.0.1:8789");
    socket.onmessage = (event: MessageEvent<string>) => {
        const packet: unknown = JSON.parse(event.data);
        if (valid(packet)) {
            handle(packet);
        } else {
            socket.close();
        }
    };
    return socket;
}
export function transport(state: State, handle: (event: Signal) => void): Send {
    let socket: WebSocket | undefined;
    let reconnect: ReturnType<typeof setTimeout>;
    function connect(): void {
        socket = open(handle);
        socket.onclose = () => {
            reset(state);
            reconnect = setTimeout(connect, RETRY);
        };
    }
    onMounted(connect);
    onBeforeUnmount(() => {
        clearTimeout(reconnect);
        if (socket) {
            socket.onclose = null;
            socket.close();
        }
    });
    return (action, extra) => {
        if (socket?.readyState === WebSocket.OPEN) {
            socket.send(JSON.stringify({ action, ...extra }));
        }
    };
}

const fields: Record<Signal["type"], string[]> = {
    ready: ["model", "layers", "heads", "vocab", "width", "neurons", "inventory"],
    lab: ["kind", "data"],
    snapshot: ["request", "data"],
    input: ["tokens", "token_ids", "reading"],
    middle: ["layer", "reading", "attention", "delta"],
    end: ["layer", "reading", "neurons", "delta", "bypass", "sample"],
    output: ["text", "target", "target_id", "scores", "ranks", "control", "watched_score"],
    paused: ["layer", "phase"],
    running: [],
    done: ["reason"],
    error: ["message"],
};
function known(key: unknown): key is Signal["type"] {
    return typeof key === "string" && Object.hasOwn(fields, key);
}
function valid(packet: unknown): packet is Signal {
    if (
        packet === null ||
        typeof packet !== "object" ||
        !("type" in packet) ||
        !known(packet.type)
    ) {
        return false;
    }
    return fields[packet.type].every((key) => Object.hasOwn(packet, key));
}
