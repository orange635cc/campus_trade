export const CATEGORIES = [
  { value: 'digital', label: '数码电子', icon: 'Monitor' },
  { value: 'books', label: '图书教材', icon: 'Reading' },
  { value: 'daily', label: '生活用品', icon: 'Box' },
  { value: 'apparel', label: '服饰鞋包', icon: 'Suitcase' },
  { value: 'sports', label: '运动健身', icon: 'Basketball' },
  { value: 'beauty', label: '美妆个护', icon: 'MagicStick' },
  { value: 'instruments', label: '乐器文创', icon: 'Microphone' },
  { value: 'other', label: '其他', icon: 'More' },
]

export const CATEGORY_MAP = Object.fromEntries(CATEGORIES.map((c) => [c.value, c]))

export const CONDITIONS = [
  { value: 'brand_new', label: '全新' },
  { value: 'nearly_new', label: '几乎全新' },
  { value: 'lightly_used', label: '轻微使用' },
  { value: 'used', label: '明显使用' },
]

export const CONDITION_MAP = Object.fromEntries(CONDITIONS.map((c) => [c.value, c]))

export const CREDIT_LEVELS = [
  { value: 'outstanding', label: '极好', color: '#f59e0b' },
  { value: 'excellent', label: '优秀', color: '#6366f1' },
  { value: 'good', label: '良好', color: '#67c23a' },
  { value: 'fair', label: '一般', color: '#909399' },
  { value: 'poor', label: '差', color: '#f56c6c' },
]

export const CREDIT_LEVEL_MAP = Object.fromEntries(CREDIT_LEVELS.map((l) => [l.value, l]))

export const ORDER_STATUS = [
  { value: 'pending_payment', label: '待付款', type: 'warning', color: '#e6a23c' },
  { value: 'escrowed', label: '托管中', type: 'primary', color: '#6366f1' },
  { value: 'shipped', label: '已发货', type: 'primary', color: '#6366f1' },
  { value: 'awaiting_confirm', label: '待确认收货', type: 'primary', color: '#8b5cf6' },
  { value: 'completed', label: '已完成', type: 'success', color: '#67c23a' },
  { value: 'cancelled', label: '已取消', type: 'info', color: '#909399' },
  { value: 'refunding', label: '退款中', type: 'warning', color: '#e6a23c' },
  { value: 'disputed', label: '纠纷中', type: 'danger', color: '#f56c6c' },
  { value: 'refunded', label: '已退款', type: 'info', color: '#909399' },
]

export const ORDER_STATUS_MAP = Object.fromEntries(ORDER_STATUS.map((s) => [s.value, s]))

export const ORDER_TIMELINE_NODES = [
  { key: 'created', status: 'pending_payment', label: '买家下单' },
  { key: 'paid', status: 'escrowed', label: '付款托管' },
  { key: 'shipped', status: 'awaiting_confirm', label: '卖家发货' },
  { key: 'confirmed', status: 'completed', label: '确认收货/放款' },
]

export const TX_TYPE_LABELS = {
  recharge: '充值',
  escrow_out: '付款托管',
  escrow_refund: '退款回款',
  release_in: '放款到账',
  arbitration_refund: '仲裁退款',
  withdraw: '提现',
  manual_adjust: '管理员调整',
}

export const CREDIT_REASON_LABELS = {
  ON_TIME_SHIP: '按时发货',
  TIMELY_CONFIRM: '及时确认收货',
  GOOD_REVIEW: '获得好评',
  BAD_REVIEW: '获得差评',
  CLEAN_COMPLETE: '零纠纷完成交易',
  WTB_DEAL: '响应求购成交',
  DISPUTE_RESPONSIBLE: '纠纷判定为责任方',
  PAYMENT_TIMEOUT: '付款超时',
  MANUAL_ADJUST: '管理员调整',
}

export const PRODUCT_STATUS_LABELS = {
  on_sale: '在售',
  off_shelf: '已下架',
  sold: '已售出',
}

export const WTB_STATUS_LABELS = {
  open: '进行中',
  satisfied: '已满足',
  closed: '已关闭',
}