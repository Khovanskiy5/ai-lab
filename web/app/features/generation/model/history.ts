import { computed, type ComputedRef, type Ref, ref, shallowRef } from "vue";

import { type Branch, type Cache, type CacheResult, remember, type Result } from "./generation";

interface History {
    node: Ref<Result | undefined>;
    leaves: Ref<Branch[]>;
    position: Ref<number>;
    cache: Ref<Cache | undefined>;
    path: ComputedRef<number[]>;
    suffix: ComputedRef<string[]>;
    accept: (result: Result) => void;
    measure: (result: CacheResult) => void;
}

function tail(node: Result | undefined): string[] {
    return node?.tokens.slice(node.tokens.length - node.path.length) ?? [];
}

export function history(): History {
    const node = shallowRef<Result>();
    const leaves = ref<Branch[]>([]);
    const position = ref(0);
    const cache = shallowRef<Cache>();
    const path = computed(() => node.value?.path ?? []);
    const suffix = computed(() => tail(node.value));
    function measure(result: CacheResult): void {
        if (result.prompt === node.value?.prompt && result.path.join() === path.value.join()) {
            cache.value = result.cache;
        }
    }
    function accept(result: Result): void {
        if (result.prompt !== node.value?.prompt) {
            leaves.value = [];
        }
        node.value = result;
        cache.value = undefined;
        position.value = Math.min(position.value, result.tokens.length - 1);
        const current = { path: result.path, tokens: suffix.value };
        leaves.value = remember(result.branches.reduce<Branch[]>(remember, leaves.value), current);
    }
    return { node, leaves, position, cache, path, suffix, accept, measure };
}
