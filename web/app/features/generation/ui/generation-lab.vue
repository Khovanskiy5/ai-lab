<script setup lang="ts">
import { computed, ref, watch } from "vue";

import type { PanelEvents, PanelProps } from "../../../contracts/workspace";
import { examples } from "../../debugger/model/examples";
import { decimal, defaults, fields, response, type Result } from "../model/generation";
import { history } from "../model/history";
import { playback } from "../model/playback";
import CacheProbe from "./cache-probe.vue";
import CandidateRace from "./candidate-race.vue";
import GenerationPath from "./generation-path.vue";
import SamplingForm from "./sampling-form.vue";

const { signal = null, ...status } = defineProps<PanelProps>();
const emit = defineEmits<PanelEvents>();

const prompt = ref(examples[0].prompt);
const settings = ref({ ...defaults });
const options = ref({ steps: 3, seed: 42, beam: 3 });
const { node, leaves, position, cache, path, suffix, accept, measure } = history();
const blocked = computed(() => !status.ready || !status.active || status.pending);
const changed = computed(() => prompt.value !== node.value?.prompt);
const stale = computed(() =>
    fields.some(([key]) => settings.value[key] !== node.value?.settings[key]),
);
const finish = computed(() => (node.value?.leaders?.length ?? 1) - 1);

const { frame, playing, pause, play } = playback(finish);
watch([() => status.active, prompt], pause);

function restart(): void {
    if (prompt.value.trim().length > 0) {
        inspect([]);
    }
}
function restore(): void {
    if (node.value !== undefined) {
        prompt.value = node.value.prompt;
    }
}
function append(id: number): void {
    inspect([...path.value, id]);
}
function probe(): void {
    request("cache");
}
function inspect(branch: number[]): void {
    request("inspect", branch);
}
function request(operation: Result["operation"] | "cache", branch = path.value): void {
    if (blocked.value) {
        return;
    }
    pause();
    emit("request", {
        operation,
        prompt: prompt.value,
        path: branch,
        ...settings.value,
        ...options.value,
        position: position.value,
    });
}

watch(
    () => signal,
    (value) => {
        if (!response(value)) {
            return;
        }
        if (value.operation === "cache") {
            measure(value);
        } else {
            pause();
            accept(value);
            frame.value = finish.value;
        }
    },
    { immediate: true },
);
const started = ref(false);
watch(
    blocked,
    () => {
        if (!blocked.value && !started.value && node.value === undefined) {
            started.value = true;
            request("inspect", []);
        }
    },
    { immediate: true },
);
</script>

<template>
    <div class="generation">
        <section>
            <h2>Продолжения Qwen</h2>
            <form @submit.prevent="restart">
                <label
                    >Начальная фраза
                    <textarea
                        v-model="prompt"
                        required
                        maxlength="400"
                        :disabled="status.pending"
                    />
                </label>
                <button type="submit" class="primary" :aria-disabled="blocked || !prompt.trim()">
                    {{ changed ? "Разобрать фразу" : "К корню дерева" }}
                </button>
                <button
                    v-if="node && changed"
                    type="button"
                    :disabled="status.pending"
                    @click="restore"
                >
                    Вернуть прежнюю фразу
                </button>
            </form>
            <template v-if="node && !changed">
                <GenerationPath
                    :node="node"
                    :suffix="suffix"
                    :leaves="leaves"
                    :blocked="blocked"
                    @inspect="inspect"
                />
                <p v-if="node.done">Ветвь завершена. Выберите более ранний шаг или другую ветвь.</p>
                <SamplingForm
                    v-else
                    v-model:settings="settings"
                    v-model:options="options"
                    :blocked="blocked"
                    :stale="stale"
                    @generate="request"
                />
                <template v-if="node.branches.length">
                    <p>
                        Сумма ln P за новые шаги после фильтров. Лучевой поиск не использует зерно.
                    </p>
                    <div class="row">
                        <button
                            v-for="branch in node.branches"
                            :key="branch.path.join()"
                            type="button"
                            :disabled="blocked"
                            :aria-pressed="branch.path.join() === path.join()"
                            @click="() => request('inspect', branch.path)"
                        >
                            {{ branch.tokens.join("") }} · {{ decimal(branch.score) }}
                        </button>
                    </div>
                </template>
            </template>
        </section>

        <template v-if="node && !changed">
            <CandidateRace
                v-if="node.leaders && node.candidates"
                v-model="frame"
                :node="node"
                :playing="playing"
                :active="status.active"
                :blocked="blocked"
                :stale="stale"
                @playback="play"
                @stop="pause"
                @append="append"
            />
            <CacheProbe
                v-model="position"
                :tokens="node.tokens"
                :blocked="blocked"
                :cache="cache"
                @probe="probe"
            />
        </template>
    </div>
</template>
