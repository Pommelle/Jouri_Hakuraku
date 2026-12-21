import { useState } from 'react';
import { probeSource, saveSource } from '../../api/sourceApi';
import type { RawObservation, SourceConfig, SourceKind } from '../../types/osint';

const CHANNEL_TEMPLATES: Record<
  'social_feed' | 'gis_sensor' | 'market_l2',
  {
    source_id: string;
    name: string;
    title: string;
    subtitle: string;
    fields: string[];
    ruleHint: string;
    sampleJson: string;
  }
> = {
  social_feed: {
    source_id: 'social-osint-feed',
    name: 'Discord / X 情报聚合流',
    title: '社交与开源情报流 (Social Feed)',
    subtitle: '适用于 Discord 频道、X List、Telegram 群去重后的事件卡片',
    fields: [
      'post_id',
      'platform',
      'author_tier',
      'timestamp',
      'text',
      'independent_confirmations',
      'media_attached',
      'indicator_id',
    ],
    ruleHint: '按 author_tier 与交叉印证数自动映射 B2–D4 评级',
    sampleJson: JSON.stringify(
      [
        {
          post_id: 'x-1892341',
          platform: 'x_feed',
          author_tier: 'osint_verified',
          timestamp: '2026-11-13T14:20:00Z',
          text: '多方行业信源交叉确认目标主体核心供应链与专项执行团队已连续两周满负荷运转',
          independent_confirmations: 4,
          media_attached: true,
          indicator_id: 'stk-01',
        },
        {
          post_id: 'dc-99201',
          platform: 'discord',
          author_tier: 'eyewitness',
          timestamp: '2026-11-13T15:05:00Z',
          text: '核心决策层临时取消本周全部外部公开路演行程，内部进入封闭静默期',
          independent_confirmations: 3,
          media_attached: true,
          indicator_id: 'trg-02',
        },
      ],
      null,
      2
    ),
  },
  gis_sensor: {
    source_id: 'gis-aoi-sensor',
    name: '关键园区与物流节点空间监测',
    title: 'GIS 地理围栏与轨迹 (GIS Sensor)',
    subtitle: '适用于园区热力、货运 AIS/ADS-B、卫星 SAR 区域活跃度与 14d 基线对比',
    fields: [
      'aoi_id',
      'aoi_name',
      'sensor_type',
      'timestamp',
      'current_count',
      'baseline_14d_avg',
      'anomaly_type',
      'summary',
      'indicator_id',
    ],
    ruleHint: '当 current_count=0 且基线≥5（或 drop_to_zero）自动触发 Silence Flip 静默告警',
    sampleJson: JSON.stringify(
      [
        {
          aoi_id: 'aoi-hub-east',
          aoi_name: '核心交付与货运枢纽',
          sensor_type: 'ais',
          timestamp: '2026-11-13T15:00:00Z',
          current_count: 0,
          baseline_14d_avg: 16.5,
          anomaly_type: 'drop_to_zero',
          summary: '过去 12 小时该枢纽常规公开物流轨迹从日均 16.5 批次突然归零',
          indicator_id: 'trg-01',
        },
        {
          aoi_id: 'aoi-plant-02',
          aoi_name: '主力制造基地二期园区',
          sensor_type: 'sar',
          timestamp: '2026-11-13T14:00:00Z',
          current_count: 14,
          baseline_14d_avg: 3.2,
          anomaly_type: 'surge',
          summary: '卫星影像识别到夜间作业与仓储吞吐密度达 14 天基线的 4.3 倍',
          indicator_id: 'stk-02',
        },
      ],
      null,
      2
    ),
  },
  market_l2: {
    source_id: 'market-l2-anomaly',
    name: '场内流动性与衍生品 L2 异动流',
    title: '金融市场 L2 与赔率 (Market L2)',
    subtitle: '适用于盘口挂单深度撤单率、信用利差跳升、预测市场赔率 Z-Score 快照',
    fields: [
      'symbol',
      'venue',
      'timestamp',
      'metric',
      'current_value',
      'z_score',
      'spread_bps',
      'summary',
      'indicator_id',
    ],
    ruleHint: '实盘数据默认评为 A1/A2；当 |z_score| ≥ 3.0 自动标记为高置信度异动',
    sampleJson: JSON.stringify(
      [
        {
          symbol: 'TARGET-CDS-5Y',
          venue: 'ICE_L2',
          timestamp: '2026-11-13T15:10:00Z',
          metric: 'bid_depth_drop_pct',
          current_value: -68.4,
          z_score: 3.8,
          spread_bps: 42.0,
          summary: '关联标的 L2 买盘前五档深度 3 分钟内撤单 68.4%，隐含违约/异动赔率偏离达 3.8σ',
          indicator_id: 'trg-03',
        },
      ],
      null,
      2
    ),
  },
};

export default function SourceRegistryPanel({
  onPreview,
  onSaved,
}: {
  onPreview: (o: RawObservation[]) => void;
  onSaved?: () => void;
}) {
  const [kind, setKind] = useState<SourceKind>('gis_sensor');
  const [inputMode, setInputMode] = useState<'payload' | 'endpoint'>('payload');
  const [form, setForm] = useState<SourceConfig>({
    source_id: CHANNEL_TEMPLATES.gis_sensor.source_id,
    name: CHANNEL_TEMPLATES.gis_sensor.name,
    kind: 'gis_sensor',
    endpoint: '',
    payload: CHANNEL_TEMPLATES.gis_sensor.sampleJson,
    method: 'GET',
    headers: {},
    enabled: true,
    metadata: {},
  });
  const [message, setMessage] = useState('');

  const patch = (p: Partial<SourceConfig>) => setForm((s) => ({ ...s, ...p }));

  const selectChannel = (nextKind: SourceKind) => {
    setKind(nextKind);
    if (nextKind === 'social_feed' || nextKind === 'gis_sensor' || nextKind === 'market_l2') {
      const tpl = CHANNEL_TEMPLATES[nextKind];
      setInputMode('payload');
      patch({
        kind: nextKind,
        source_id: tpl.source_id,
        name: tpl.name,
        payload: tpl.sampleJson,
        endpoint: '',
      });
    } else {
      setInputMode('endpoint');
      patch({
        kind: nextKind,
        source_id: 'custom-source-01',
        name: '通用外部数据源',
        payload: '',
        endpoint: 'mock://source',
      });
    }
    setMessage('');
  };

  const fillTemplate = () => {
    if (kind === 'social_feed' || kind === 'gis_sensor' || kind === 'market_l2') {
      patch({ payload: CHANNEL_TEMPLATES[kind].sampleJson });
      setMessage('已填入标准 JSON 模板');
    }
  };

  const probe = async () => {
    setMessage('正在解析并校验数据格式…');
    try {
      const payloadToSend =
        inputMode === 'payload'
          ? { ...form, endpoint: undefined }
          : { ...form, payload: undefined };
      const r = await probeSource(payloadToSend);
      onPreview(r.observations);
      setMessage(`${r.ok ? '✓' : '×'} ${r.message}`);
    } catch (e) {
      setMessage(String(e));
    }
  };

  const save = async () => {
    const payloadToSend =
      inputMode === 'payload'
        ? { ...form, endpoint: undefined }
        : { ...form, payload: undefined };
    await saveSource(payloadToSend);
    setMessage('✓ 数据源已保存，收集证据时将自动接入');
    onSaved?.();
  };

  const activeTemplate =
    kind === 'social_feed' || kind === 'gis_sensor' || kind === 'market_l2'
      ? CHANNEL_TEMPLATES[kind]
      : null;

  return (
    <section className="card setup-card">
      <div className="card-kicker">02 // DEDICATED SOURCE CHANNELS</div>
      <div className="card-title">
        <div>
          <h2>接入你整理好的外部数据源</h2>
          <p>
            选择对应的专用入口，直接粘贴你在外部整理好的标准 JSON，或填写返回该格式的接口/文件路径。
          </p>
        </div>
      </div>

      {/* 3 Dedicated Channel Cards + 1 Generic Selector */}
      <div className="channel-selector-grid">
        {(
          [
            ['social_feed', '01 // 社交信息流', 'Discord / X / TG 提纯卡片'],
            ['gis_sensor', '02 // GIS 空间轨迹', '围栏目标数 & 基线静默对比'],
            ['market_l2', '03 // 金融市场 L2', '盘口撤单率 & Z-Score 异动'],
          ] as const
        ).map(([k, code, desc]) => (
          <button
            type="button"
            key={k}
            className={`channel-card ${kind === k ? 'active' : ''}`}
            onClick={() => selectChannel(k)}
          >
            <small>{code}</small>
            <strong>
              {k === 'social_feed'
                ? 'Discord / X 信息流口'
                : k === 'gis_sensor'
                ? 'GIS / 航迹传感器口'
                : '金融 L2 / 赔率口'}
            </strong>
            <span>{desc}</span>
          </button>
        ))}

        <button
          type="button"
          className={`channel-card ${
            !['social_feed', 'gis_sensor', 'market_l2'].includes(kind) ? 'active' : ''
          }`}
          onClick={() => selectChannel('url')}
        >
          <small>04 // 通用源</small>
          <strong>URL / RSS / 本地文件</strong>
          <span>标准网页、RSS 订阅或 CSV</span>
        </button>
      </div>

      {activeTemplate && (
        <div className="channel-spec-bar">
          <div className="spec-fields">
            <span className="spec-label">标准字段：</span>
            {activeTemplate.fields.map((f) => (
              <code key={f} className="spec-field-pill">
                {f}
              </code>
            ))}
          </div>
          <div className="spec-rule-hint">{activeTemplate.ruleHint}</div>
        </div>
      )}

      <div className="form-grid">
        <label>
          <span>数据源标识 (SOURCE ID)</span>
          <input
            className="osint-input mono-input"
            value={form.source_id}
            onChange={(e) => patch({ source_id: e.target.value })}
          />
        </label>
        <label>
          <span>显示名称</span>
          <input
            className="osint-input"
            value={form.name}
            onChange={(e) => patch({ name: e.target.value })}
          />
        </label>

        {!activeTemplate && (
          <label>
            <span>通用源协议</span>
            <select
              className="osint-input"
              value={kind}
              onChange={(e) => selectChannel(e.target.value as SourceKind)}
            >
              <option value="url">URL 接口</option>
              <option value="rss">RSS / Atom</option>
              <option value="api">JSON API</option>
              <option value="file">本地文件 (File)</option>
            </select>
          </label>
        )}

        <div className="wide intake-mode-bar">
          <div className="window-pills">
            <button
              type="button"
              className={`window-pill ${inputMode === 'payload' ? 'active' : ''}`}
              onClick={() => setInputMode('payload')}
            >
              直接粘贴 JSON 数据
            </button>
            <button
              type="button"
              className={`window-pill ${inputMode === 'endpoint' ? 'active' : ''}`}
              onClick={() => setInputMode('endpoint')}
            >
              接口 URL / 本地文件路径
            </button>
          </div>

          {inputMode === 'payload' && activeTemplate && (
            <button type="button" className="ghost-button sm" onClick={fillTemplate}>
              重置为标准模板
            </button>
          )}
        </div>

        {inputMode === 'payload' ? (
          <label className="wide">
            <span>JSON 数据内容（支持数组 `[...]` 或单条对象，可指定 `indicator_id` 自动挂钩指标）</span>
            <textarea
              className="json-payload-textarea"
              value={form.payload || ''}
              onChange={(e) => patch({ payload: e.target.value })}
              rows={10}
              placeholder="在此粘贴你在外部整理好的 JSON 数组…"
            />
          </label>
        ) : (
          <label className="wide">
            <span>接口 URL 或本地文件路径</span>
            <input
              className="osint-input mono-input"
              value={form.endpoint || ''}
              placeholder="https://… 或 /path/to/data.json 或 mock://source"
              onChange={(e) => patch({ endpoint: e.target.value })}
            />
          </label>
        )}
      </div>

      <div className="form-actions">
        <span className="form-message">{message}</span>
        <button type="button" className="ghost-button" onClick={probe}>
          ◌ 解析并预览效果
        </button>
        <button type="button" className="solid-button" onClick={save}>
          保存并接入该数据源
        </button>
      </div>
    </section>
  );
}
