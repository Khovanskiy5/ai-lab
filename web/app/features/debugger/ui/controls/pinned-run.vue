<script setup lang="ts">
import { description, percent } from "../../../../contracts/trace";
import { session } from "../../model/session";

const {
    reference,
    run,
    prediction,
    guess_layer: guessed,
    current,
    previous,
    selected_pass: offset,
    frame,
    selected_layer: layer,
} = session();
function unpin(): void {
    reference.value = undefined;
}
</script>
<template>
    <div class="compare">
        <template v-if="reference && run">
            <b
                v-if="
                    reference !== run &&
                    prediction &&
                    run.disabled_layer === guessed &&
                    !run.disabled_head &&
                    run.prompt === reference.prompt &&
                    current?.control &&
                    current.target
                "
                >{{
                    (current.target !== current.control.leader) === (prediction === "Сменится")
                        ? "Верно!"
                        : "В этот раз иначе."
                }}
                На этом шаге лидер
                {{
                    current.target === current.control.leader ? "остался прежним" : "изменился"
                }}.</b
            >
            <p
                v-if="
                    reference !== run &&
                    current &&
                    previous &&
                    current.token_ids.join() !== previous.token_ids.join()
                "
            >
                Входы на этом шаге отличаются. Изменение нельзя объяснять только одним слоем.
            </p>
            <div class="row between">
                <b>Закреплено · {{ description(reference) }}</b
                ><button type="button" @click="unpin">Открепить</button>
            </div>
            <div class="sentence">
                {{ reference.prompt }}<mark>{{ reference.text }}</mark>
            </div>
            <p v-if="reference === run">
                Запустите ещё раз с другими параметрами. Здесь появится сравнение.
            </p>
            <p
                v-else-if="
                    previous?.target &&
                    current?.watched_score !== undefined &&
                    current.watched_score !== null
                "
            >
                Токен {{ offset + 1 }} · вероятность <code>{{ previous.target }}</code
                >: {{ percent(previous.layers.at(-1)!.end!.score!) }} →
                {{ percent(current.watched_score) }}. Новый лидер: <code>{{ current.target }}</code
                >.
            </p>
            <p v-if="reference !== run && previous?.layers[layer - 1]?.end && frame?.end">
                Лидер после слоя {{ layer }}: {{ previous.layers[layer - 1]!.end!.top[0]![0] }} →
                {{ frame.end.top[0]![0] }}
            </p>
        </template>
    </div>
</template>
