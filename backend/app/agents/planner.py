import re
from typing import Any
from app.schemas.indicator_tree import Indicator, IndicatorTree, SignalModality
from app.services.model_gateway import model_gateway

PLANNER_SYSTEM_PROMPT = """你是开源情报与事件前兆研判系统的指标拆解专家（Planner）。
你的任务是将用户输入的任意领域研判议题（涵盖宏观金融、商业并购/违约、监管政策、科技产品与供应链、社会舆情、地缘安全等）拆解为 8 到 11 个【具体、可公开观测、可证伪】的前兆指标。

必须严格按以下四类通用信号属性（modality）分类，严禁套用与议题无关的军事模板：
1. HARD_STOCK_SHOW（前置筹备 / 存量基础，生成 3-4 个）：
   事件发生所必需的资源积累、资金/头寸归集、产能排期、人员调配、基础设施或制度铺垫。特征是已投入真实成本，未撤回前势能持续有效。
2. HARD_CONSUMABLE_TRIGGER（临界触发 / 不可逆异动，生成 3-4 个）：
   临近落地（24-72h 级别）的高沉没成本、短窗口期、难以撤回的临门动作，或日常惯例信号的【反常中断/静默反转】（如核心高管行程突然清空、常规披露断更、关键接口/通道停摆、流动性骤撤）。
3. PEACE_HARD_BRAKE（刚性阻断 / 一票否决，生成 1-2 个）：
   客观法律、财务、技术或物理上的硬性否决门槛（如前置审批被驳回、法定锁定期未满、核心设施停摆、关键账户冻结）。只要激活一项即可排除短期内落地。
4. NARRATIVE_SOFT（舆论表态 / 低成本叙事，生成 1-2 个）：
   零成本或低成本的官方公关口径、辟谣声明、媒体放风或市场口头预期。仅作计算言行背离度（Say-Do Gap）的参照，不抵消硬信号。

输出要求：
- 只输出严格合法的 JSON 对象，格式固定为：
  {"indicators": [{"title": "指标标题", "description": "具体公开观测方式", "dimension": "领域", "modality": "HARD_STOCK_SHOW", "days_active": 5}]}
- modality 只能取 HARD_STOCK_SHOW、HARD_CONSUMABLE_TRIGGER、PEACE_HARD_BRAKE、NARRATIVE_SOFT 之一。
- 每个指标必须紧扣用户议题中的具体主体、行业与机制，title 简洁（8-22 字），description 明确指出通过什么公开渠道或数据指标来观测。
- dimension 填写贴合该议题的简短领域词（2-4 字，如：资金、供应链、监管、治理、运营、技术、市场、舆情、法务、安全等）。
- days_active 为当前假设下该类型信号的典型已持续天数整数（0-45）。"""

PLANNER_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "indicators": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "description": {"type": "string"},
                    "dimension": {"type": "string"},
                    "modality": {
                        "type": "string",
                        "enum": [
                            "HARD_STOCK_SHOW",
                            "HARD_CONSUMABLE_TRIGGER",
                            "PEACE_HARD_BRAKE",
                            "NARRATIVE_SOFT",
                        ],
                    },
                    "days_active": {"type": "integer"},
                },
                "required": ["title", "description", "dimension", "modality", "days_active"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["indicators"],
    "additionalProperties": False,
}

_PREFIX_MAP = {
    SignalModality.HARD_STOCK_SHOW: "stk",
    SignalModality.HARD_CONSUMABLE_TRIGGER: "trg",
    SignalModality.PEACE_HARD_BRAKE: "blk",
    SignalModality.NARRATIVE_SOFT: "nar",
}


def _extract_topic_focus(hypothesis: str) -> str:
    cleaned = re.sub(
        r"^(评估|研判|分析|预测|判断|未来\s*\d+[\-–~至]\d*\s*[天日周月年]内?|未来\s*\d+\s*[天日周月年]内?)+",
        "",
        hypothesis.strip(),
    )
    cleaned = re.sub(r"(的概率.*|的可能性.*|是否会.*|会不会.*|[？?。！!]+)$", "", cleaned).strip()
    return (cleaned[:18] if cleaned else hypothesis.strip()[:18]) or "目标主体"


def _assign_clean_ids(raw_items: list[dict[str, Any]], window_days: int) -> list[Indicator]:
    counters = {m: 0 for m in SignalModality}
    indicators: list[Indicator] = []
    for item in raw_items:
        try:
            mod = SignalModality(item["modality"])
        except Exception:
            continue
        title = str(item.get("title") or "").strip()
        if not title:
            continue
        counters[mod] += 1
        ind_id = f"{_PREFIX_MAP[mod]}-{counters[mod]:02d}"
        days = max(0, min(int(item.get("days_active") or 0), 365))
        indicators.append(
            Indicator(
                id=ind_id,
                title=title,
                description=str(item.get("description") or "通过公开披露与高频数据交叉验证").strip(),
                dimension=str(item.get("dimension") or "综合").strip()[:8],
                modality=mod,
                selected=True,
                days_active=days,
            )
        )
    return indicators


def build_indicator_tree(
    hypothesis: str, window_days: int, regenerate: bool = False
) -> IndicatorTree:
    """Domain-adaptive deterministic fallback when LLM is in mock:// mode or unavailable."""
    focus = _extract_topic_focus(hypothesis)
    h = hypothesis.lower()

    if any(k in h for k in ("并购", "收购", "融资", "违约", "暴雷", "重组", "退市", "财报", "债务", "股价", "降息", "加息", "汇率")):
        rows = [
            (f"{focus}专项资金或头寸持续归集", "大额托管账户、质押变更或流动性头寸出现结构性集中", "资金", SignalModality.HARD_STOCK_SHOW, 22),
            (f"{focus}外部律所/投行或审计团队进驻", "专项法律顾问、财务顾问或清算组人员排期锁定", "治理", SignalModality.HARD_STOCK_SHOW, 9),
            ("关联方交易与资产划转前置铺垫", "工商变更、子公司股权质押或供应链账期异常调整", "运营", SignalModality.HARD_STOCK_SHOW, 5),
            ("核心常规披露或路演日程反常静默", "惯常高频互动、定例沟通或数据更新突然中断归零", "舆情", SignalModality.HARD_CONSUMABLE_TRIGGER, 1),
            ("场内 L2 流动性骤撤或信用利差跳升", "盘口深度短时大幅撤单、期权隐含波动率或对冲成本突破 3σ", "市场", SignalModality.HARD_CONSUMABLE_TRIGGER, 0),
            ("关键签字人/高管非公开闭门召集", "核心决策层临时取消外部公开行程并启动内部静默期", "治理", SignalModality.HARD_CONSUMABLE_TRIGGER, 0),
            ("交易停牌申请或清算通道临时锁定", "提交不可逆的监管备案、停牌窗口或结算冻结指令", "监管", SignalModality.HARD_CONSUMABLE_TRIGGER, 0),
            ("前置法定审批未获通过或资产被司法冻结", "关键监管批文驳回或标的核心资产处于限制处分状态", "法务", SignalModality.PEACE_HARD_BRAKE, 0),
            ("法定公示期或锁定期硬性约束未满", "受制于强制合规时间窗口，物理或法律上无法在期内交割", "合规", SignalModality.PEACE_HARD_BRAKE, 0),
            ("官方公关口径持续辟谣或释放维稳表态", "低成本口头澄清或媒体放风，需与实际资金动作交叉核验", "公关", SignalModality.NARRATIVE_SOFT, 6),
        ]
    elif any(k in h for k in ("发布", "上线", "芯片", "模型", "算力", "开源", "产品", "量产", "供应链", "停产")):
        rows = [
            (f"{focus}上游供应链备货与排产锁定", "核心代工产能、关键元器件采购或算力集群已完成预留", "供应链", SignalModality.HARD_STOCK_SHOW, 22),
            ("SDK / API 依赖库与文档仓库前置提交", "代码分支冻结、版本号预埋、兼容性补丁或开发者生态就绪", "技术", SignalModality.HARD_STOCK_SHOW, 7),
            ("渠道商培训与评测保密协议（NDA）签署", "核心合作伙伴已完成内测交付或线下渠道物料分发", "运营", SignalModality.HARD_STOCK_SHOW, 4),
            ("主干测试分支或公开构建流水线突然静默", "日常公开提交突停并转入封版冻结状态", "技术", SignalModality.HARD_CONSUMABLE_TRIGGER, 1),
            ("CDN 静态资源、域名解析或定价页预上线", "生产环境边缘节点出现高成本带宽扩容或新路由配置", "基础设施", SignalModality.HARD_CONSUMABLE_TRIGGER, 0),
            ("核心合作方与媒体定向邀请函锁定档期", "不可逆场地、直播流或全球同步发布窗口完成排期", "市场", SignalModality.HARD_CONSUMABLE_TRIGGER, 0),
            ("关键合规认证/版号/入网许可尚未获批", "缺少强制准入资质，客观上无法在窗口期内正式商业化交付", "合规", SignalModality.PEACE_HARD_BRAKE, 0),
            ("核心良率或安全基线阻塞性缺陷未清零", "关键技术瓶颈导致发布计划被迫挂起", "技术", SignalModality.PEACE_HARD_BRAKE, 0),
            ("高管社交媒体预热或行业传闻放风", "低成本营销造势或竞品舆论干扰，不能替代交付物硬指标", "舆情", SignalModality.NARRATIVE_SOFT, 5),
        ]
    else:
        rows = [
            (f"围绕「{focus}」的核心资源与预算持续前置集结", "关键资金、产能、运力或专项执行团队已完成实质性调配且未撤回", "资源", SignalModality.HARD_STOCK_SHOW, 23),
            (f"「{focus}」相关基础设施与跨部门协同就位", "配套系统、物流保障、制度立项或前置联动机制进入热备状态", "运营", SignalModality.HARD_STOCK_SHOW, 7),
            ("外围关联主体头寸与风险敞口提前调整", "上下游合作方、保险定价或关联机构出现一致性防御/备战调仓", "市场", SignalModality.HARD_STOCK_SHOW, 4),
            ("执行末端配套物资与专项保障前推", "高针对性的专用资源完成最后一公里部署", "执行", SignalModality.HARD_STOCK_SHOW, 2),
            ("日常高频公开信号或例行沟通突然反常归零", "长期稳定的公开数据流、例行排期或常规披露突然中断（静默反转）", "信号", SignalModality.HARD_CONSUMABLE_TRIGGER, 1),
            ("高沉没成本、短有效期耗材或专项通道启用", "一旦启动难以撤回且维持成本极高的临门执行动作", "执行", SignalModality.HARD_CONSUMABLE_TRIGGER, 0),
            ("关联市场风险定价或流动性深度出现 ≥3σ 跳变", "真金白银的保费、赔率、汇率或盘口深度发生非线性突变", "金融", SignalModality.HARD_CONSUMABLE_TRIGGER, 0),
            ("关键执行窗口清场或非核心人员/业务临时疏散", "为重大动作腾出通道的排他性准备措施", "调度", SignalModality.HARD_CONSUMABLE_TRIGGER, 0),
            ("核心主体的物理/技术/资金硬性能力缺失", "关键载体处于检修、冻结或不可用状态，客观上无法支撑事件落地", "约束", SignalModality.PEACE_HARD_BRAKE, 0),
            ("外部刚性法律、监管或关键节点方一票否决", "必经审批驳回或关键通道方明确施加硬性阻断", "合规", SignalModality.PEACE_HARD_BRAKE, 0),
            ("公开官方表态与媒体叙事持续释放缓和/常规口径", "低成本口头声明与舆论降温放风，需与实际硬动作比对言行背离度", "舆情", SignalModality.NARRATIVE_SOFT, 8),
        ]

    if regenerate:
        # Shuffle / shift secondary angle when user explicitly clicks regenerate in offline mode
        alt_extra = [
            (f"「{focus}」核心执行层人事或签字权限异动", "关键岗位授权变更、专项工作组设立或突发休假离岗", "治理", SignalModality.HARD_STOCK_SHOW, 11),
            (f"「{focus}」上下游关联方避险对冲动作激增", "合作方临时修改结算条款、缩短账期或锁定替代方案", "供应链", SignalModality.HARD_CONSUMABLE_TRIGGER, 2),
            ("第三方独立监测渠道出现异常高频检索或备案痕迹", "商标/域名/专利/监管备案库出现与常规节奏背离的新增记录", "合规", SignalModality.HARD_CONSUMABLE_TRIGGER, 1),
        ]
        rows = alt_extra + rows[1:-1] + [rows[-1]]

    raw_items = [
        {
            "title": t,
            "description": d,
            "dimension": dim,
            "modality": m.value,
            "days_active": days,
        }
        for t, d, dim, m, days in rows
    ]
    return IndicatorTree(
        hypothesis=hypothesis,
        window_days=window_days,
        indicators=_assign_clean_ids(raw_items, window_days),
    )


async def generate_indicator_tree(
    hypothesis: str, window_days: int, regenerate: bool = False
) -> IndicatorTree:
    """Dynamically decompose any user hypothesis via Master/Worker LLM, falling back cleanly if offline."""
    rethink_clause = (
        "\n【重新拆解指令】：用户请求换一组全新的观测视角，请重点挖掘二阶前兆、上下游侧面验证信号与反常静默指标，避免与常规表层指标雷同。"
        if regenerate
        else ""
    )
    messages = [
        {"role": "system", "content": PLANNER_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": f"研判议题：{hypothesis}\n观测时间窗口：{window_days} 天{rethink_clause}\n请围绕该议题生成专属的可观测指标树 JSON。",
        },
    ]
    temp = 0.7 if regenerate else 0.25
    # Try faster worker or master seamlessly; prefer master first unless regenerate wants fast/diverse response
    for role in ("master", "worker"):
        try:
            result = await model_gateway.complete(
                role, messages, PLANNER_SCHEMA, temperature=temp
            )
            raw_list = result.get("structured", {}).get("indicators", [])
            if isinstance(raw_list, list) and raw_list:
                indicators = _assign_clean_ids(raw_list, window_days)
                has_stock = any(i.modality == SignalModality.HARD_STOCK_SHOW for i in indicators)
                trigger_cnt = sum(
                    i.modality == SignalModality.HARD_CONSUMABLE_TRIGGER for i in indicators
                )
                if has_stock and trigger_cnt >= 2 and len(indicators) >= 5:
                    return IndicatorTree(
                        hypothesis=hypothesis,
                        window_days=window_days,
                        indicators=indicators,
                    )
        except Exception:
            continue

    return build_indicator_tree(hypothesis, window_days, regenerate=regenerate)
