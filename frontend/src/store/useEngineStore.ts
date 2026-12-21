import { create } from 'zustand';
import type {
  DebateMessage,
  Evidence,
  Indicator,
  IndicatorTree,
  ProviderStatus,
  RawObservation,
  Report,
  SourceStatus,
} from '../types/osint';

interface State {
  stage: string;
  threadId?: string;
  pendingHypothesis?: string;
  tree?: IndicatorTree;
  observations: RawObservation[];
  evidence: Evidence[];
  intelligenceGaps: string[];
  debate: DebateMessage[];
  report?: Report;
  providers: ProviderStatus[];
  sources: SourceStatus[];
  selectedEvidenceId?: string;
  error?: string;
  setStage: (v: string) => void;
  setThreadId: (v?: string) => void;
  setTree: (v?: IndicatorTree) => void;
  beginNewInvestigation: (hypothesis: string) => void;
  updateIndicator: (id: string, selected: boolean) => void;
  addIndicator: (indicator: Indicator) => void;
  removeIndicator: (id: string) => void;
  bindSource: (id: string, sourceIds: string[]) => void;
  setObservations: (v: RawObservation[]) => void;
  setEvidence: (v: Evidence[]) => void;
  setIntelligenceGaps: (v: string[]) => void;
  addDebate: (v: DebateMessage) => void;
  setReport: (v?: Report) => void;
  setProviders: (v: ProviderStatus[]) => void;
  setSources: (v: SourceStatus[]) => void;
  setSelectedEvidenceId: (v?: string) => void;
  setError: (v?: string) => void;
  reset: (v?: ProviderStatus[]) => void;
}

export const useEngineStore = create<State>((set) => ({
  stage: 'setup',
  observations: [],
  evidence: [],
  intelligenceGaps: [],
  debate: [],
  providers: [],
  sources: [],
  selectedEvidenceId: undefined,
  setStage: (stage) => set({ stage }),
  setThreadId: (threadId) => set({ threadId }),
  setTree: (tree) => set({ tree }),
  beginNewInvestigation: (hypothesis) =>
    set({
      stage: 'planner',
      threadId: undefined,
      pendingHypothesis: hypothesis,
      tree: undefined,
      evidence: [],
      intelligenceGaps: [],
      debate: [],
      report: undefined,
      selectedEvidenceId: undefined,
      error: undefined,
    }),
  updateIndicator: (id, selected) =>
    set((s) =>
      s.tree
        ? {
            tree: {
              ...s.tree,
              indicators: s.tree.indicators.map((i) =>
                i.id === id ? { ...i, selected } : i
              ),
            },
          }
        : {}
    ),
  addIndicator: (indicator) =>
    set((s) =>
      s.tree
        ? {
            tree: {
              ...s.tree,
              indicators: [...s.tree.indicators, indicator],
            },
          }
        : {}
    ),
  removeIndicator: (id) =>
    set((s) =>
      s.tree
        ? {
            tree: {
              ...s.tree,
              indicators: s.tree.indicators.filter((i) => i.id !== id),
            },
          }
        : {}
    ),
  bindSource: (id, sourceIds) =>
    set((s) =>
      s.tree
        ? {
            tree: {
              ...s.tree,
              indicators: s.tree.indicators.map((i) =>
                i.id === id ? { ...i, source_ids: sourceIds } : i
              ),
            },
          }
        : {}
    ),
  setObservations: (observations) => set({ observations }),
  setEvidence: (evidence) => set({ evidence }),
  setIntelligenceGaps: (intelligenceGaps) => set({ intelligenceGaps }),
  addDebate: (message) =>
    set((s) => {
      const exists = s.debate.some(
        (m) => m.team === message.team && m.round === message.round && m.text === message.text
      );
      return exists ? {} : { debate: [...s.debate, message] };
    }),
  setReport: (report) => set({ report }),
  setProviders: (providers) => set({ providers }),
  setSources: (sources) => set({ sources }),
  setSelectedEvidenceId: (selectedEvidenceId) => set({ selectedEvidenceId }),
  setError: (error) => set({ error }),
  reset: (providers) =>
    set({
      stage: 'setup',
      threadId: undefined,
      pendingHypothesis: undefined,
      tree: undefined,
      observations: [],
      evidence: [],
      intelligenceGaps: [],
      debate: [],
      report: undefined,
      selectedEvidenceId: undefined,
      error: undefined,
      providers: providers || [],
    }),
}));
