<script setup lang="ts">
import { description, percent } from "../../../../contracts/trace";
import FirstChoice from "../../../tutorial/ui/first-choice.vue";
import { session } from "../../model/session";
import PinnedRun from "./pinned-run.vue";

const {
    mode,
    run,
    reference,
    trace_mode: tracing,
    busy,
    pin,
    model,
    selected_pass: offset,
    selected_layer: layer,
    inspect,
    follow,
    jump,
    current,
} = session();
const lifetime = 1000;
function download(): void {
    const link = document.createElement("a");
    link.href = URL.createObjectURL(
        new Blob([JSON.stringify({ model: model.value, run: run.value })], {
            type: "application/json",
        }),
    );
    link.download = "trace.json";
    link.click();
    setTimeout(() => {
        URL.revokeObjectURL(link.href);
    }, lifetime);
}
</script>
<template>
    <section :hidden="!run || !tracing">
        <template v-if="run && tracing">
            <p v-if="run.patch_layer">
                Перенос после слоя {{ run.patch_layer }}, шаг {{ run.patch_offset + 1 }} ·
                {{
                    run.passes[run.patch_offset]?.layers[run.patch_layer - 1]?.patched
                        ? "применён"
                        : "ещё не применён"
                }}
            </p>
            <div class="row between">
                <b>{{ description(run) }}</b>
                <div class="row">
                    <button
                        type="button"
                        :disabled="busy || !run.passes.some((p) => p.target)"
                        @click="pin"
                    >
                        Закрепить для сравнения</button
                    ><button type="button" @click="download">Скачать JSON</button>
                </div>
            </div>
            <div class="sentence">
                {{ run.prompt }}<mark>{{ run.text }}</mark>
            </div>
            <FirstChoice v-if="mode === 0 && run.passes[0]?.target" :pass="run.passes[0]" />
            <div class="row">
                <button
                    v-for="(pass, i) in run.passes"
                    :key="i"
                    type="button"
                    :aria-pressed="offset === i"
                    @click="() => inspect(i, Math.min(layer, pass.layers.length || 1))"
                >
                    {{ i + 1 }} · {{ pass.target ?? "…" }}</button
                ><button v-if="!follow" type="button" @click="jump">К текущему шагу →</button>
            </div>
            <div v-if="current?.control" class="compare">
                <b>Тот же вход, без вмешательства → с вмешательством</b>
                <p>
                    Лидер: <code>{{ current.control.leader }}</code> →
                    <code>{{ current.target }}</code
                    >. Вероятность <code>{{ current.control.candidate }}</code
                    >: {{ percent(current.control.before) }} → {{ percent(current.control.after) }}.
                </p>
                <details>
                    <summary>Чем отличаются оценки двух вариантов?</summary>
                    <p>
                        До перевода в проценты: оценка {{ current.control.candidate }} минус оценка
                        {{ current.control.other }}. Разность логитов:
                        {{ current.control.gap_before.toFixed(3) }} →
                        {{ current.control.gap_after.toFixed(3) }}. Плюс означает, что первый
                        вариант выше второго. В контрольном расчёте нет вмешательств, но уже
                        сгенерированный текст тот же.
                    </p>
                </details>
            </div>
            <PinnedRun v-if="reference" />
        </template>
    </section>
</template>
