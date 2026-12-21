import { useEffect, useState } from 'react';
import { listProviders, saveProvider, testProvider } from '../../api/providerApi';
import type { ModelRole, ProviderConfig } from '../../types/osint';

const defaults: Record<ModelRole, ProviderConfig> = {
  worker: {
    provider_id: 'kobe-worker',
    endpoint: 'https://kobehelicopter.asia/v1',
    model_name: 'gpt-6-mini',
    role: 'worker',
    api_key: '',
    timeout_seconds: 60,
    enabled: true,
  },
  master: {
    provider_id: 'kobe-master',
    endpoint: 'https://kobehelicopter.asia/v1',
    model_name: 'gemini-4-carbon-high',
    role: 'master',
    api_key: '',
    timeout_seconds: 90,
    enabled: true,
  },
};

function ProviderNode({
  role,
  value,
  hasSavedKey,
  onChange,
  onSaved,
}: {
  role: ModelRole;
  value: ProviderConfig;
  hasSavedKey: boolean;
  onChange: (next: ProviderConfig) => void;
  onSaved: () => void;
}) {
  const [status, setStatus] = useState<string>('READY');
  const [errorDetail, setErrorDetail] = useState<string>('');
  const patch = (part: Partial<ProviderConfig>) => onChange({ ...value, ...part });

  const test = async () => {
    setStatus('TESTING');
    setErrorDetail('');
    try {
      const result = await testProvider(value);
      if (result.ok) {
        setStatus(`ONLINE · ${result.latency_ms ?? '—'}ms`);
      } else {
        setStatus('UNREACHABLE');
        setErrorDetail(result.message || '连接失败');
      }
    } catch (err) {
      setStatus('UNREACHABLE');
      setErrorDetail(String(err));
    }
  };

  const save = async () => {
    setErrorDetail('');
    await saveProvider(value);
    onSaved();
    patch({ api_key: '' });
    setStatus('SAVED');
  };

  const statusTone =
    status.startsWith('ONLINE') || status === 'SAVED'
      ? 'online'
      : status === 'UNREACHABLE'
      ? 'error'
      : status === 'TESTING'
      ? 'testing'
      : 'idle';

  return (
    <div className={`provider-node ${role}`}>
      <div className="provider-node-head">
        <div>
          <div className="node-title-row">
            <span className="node-dot" />
            <strong>{role === 'worker' ? 'Worker 节点' : 'Master 节点'}</strong>
          </div>
        </div>
        <span className={`node-status status-${statusTone}`}>{status}</span>
      </div>

      <label>
        <span>MODEL</span>
        <input
          className="osint-input mono-input"
          value={value.model_name}
          placeholder={role === 'worker' ? '例如 gpt-4o-mini / qwen-plus' : '例如 gpt-4o / deepseek-chat'}
          onChange={(e) => patch({ model_name: e.target.value })}
        />
      </label>

      <label>
        <span>ENDPOINT</span>
        <input
          className="osint-input mono-input"
          value={value.endpoint}
          placeholder="https://api.openai.com/v1 或 mock://local"
          onChange={(e) => patch({ endpoint: e.target.value })}
        />
      </label>

      <div className="provider-inline">
        <label>
          <span>TIMEOUT (S)</span>
          <input
            className="osint-input mono-input"
            type="number"
            value={value.timeout_seconds}
            onChange={(e) => patch({ timeout_seconds: +e.target.value })}
          />
        </label>
        <label>
          <span>API KEY</span>
          <input
            className="osint-input"
            type="password"
            value={value.api_key || ''}
            placeholder={hasSavedKey ? '已保存服务端密钥（留空沿用）' : '输入 API Key（mock:// 无需填写）'}
            onChange={(e) => patch({ api_key: e.target.value })}
          />
        </label>
      </div>

      {errorDetail && (
        <div className="form-message" style={{ color: 'var(--red)', marginTop: 10 }}>
          {errorDetail}
        </div>
      )}

      <div className="provider-actions">
        <button type="button" className="ghost-button" onClick={test}>
          ◌ 测试连接
        </button>
        <button type="button" className="solid-button" onClick={save}>
          保存
        </button>
      </div>
    </div>
  );
}

export default function ModelConnectionPanel({ onSaved }: { onSaved: () => void }) {
  const [configs, setConfigs] = useState<Record<ModelRole, ProviderConfig>>(defaults);
  const [savedKeys, setSavedKeys] = useState<Record<ModelRole, boolean>>({
    worker: false,
    master: false,
  });

  const syncFromBackend = () => {
    listProviders()
      .then((res) => {
        if (!res.items.length) return;
        setConfigs((prev) => {
          const next = { ...prev };
          const keyFlags = { worker: false, master: false };
          for (const item of res.items) {
            if (item.role === 'worker' || item.role === 'master') {
              next[item.role] = {
                ...next[item.role],
                provider_id: item.provider_id,
                endpoint: item.endpoint,
                model_name: item.model_name,
                enabled: item.enabled,
                api_key: '',
              };
              keyFlags[item.role] = item.configured;
            }
          }
          setSavedKeys(keyFlags);
          return next;
        });
      })
      .catch(() => {});
  };

  useEffect(() => {
    syncFromBackend();
  }, []);

  const useMockOffline = async () => {
    const next: Record<ModelRole, ProviderConfig> = {
      worker: { ...defaults.worker, endpoint: 'mock://worker', model_name: 'mock-worker', api_key: '' },
      master: { ...defaults.master, endpoint: 'mock://master', model_name: 'mock-master', api_key: '' },
    };
    setConfigs(next);
    await saveProvider(next.worker);
    await saveProvider(next.master);
    syncFromBackend();
    onSaved();
  };

  return (
    <section className="card setup-card model-panel">
      <div className="section-label">01 // MODEL ROUTER</div>
      <div className="model-panel-heading">
        <div>
          <h2>模型节点</h2>
        </div>
        <button type="button" className="ghost-button sm" onClick={useMockOffline}>
          切换为本地规则模式 (mock://)
        </button>
      </div>
      <div className="provider-grid">
        <ProviderNode
          role="worker"
          value={configs.worker}
          hasSavedKey={savedKeys.worker}
          onChange={(value) => setConfigs({ ...configs, worker: value })}
          onSaved={() => {
            syncFromBackend();
            onSaved();
          }}
        />
        <ProviderNode
          role="master"
          value={configs.master}
          hasSavedKey={savedKeys.master}
          onChange={(value) => setConfigs({ ...configs, master: value })}
          onSaved={() => {
            syncFromBackend();
            onSaved();
          }}
        />
      </div>
    </section>
  );
}
