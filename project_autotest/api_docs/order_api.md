# Order API Documentation

订单管理相关API接口文档

## Base URL

```
http://api.example.com
```

## Endpoints

### 1. 创建订单

**POST** `/api/orders`

创建新的订单

#### Request Body

```json
{
  "user_id": 12345,
  "products": [
    {
      "product_id": 1001,
      "quantity": 2,
      "price": 5999.00
    },
    {
      "product_id": 1002,
      "quantity": 1,
      "price": 3999.00
    }
  ],
  "shipping_address": {
    "recipient": "张三",
    "phone": "13800138000",
    "address": "北京市朝阳区xxx街道xxx号"
  },
  "payment_method": "alipay"
}
```

#### Parameters

| 参数 | 类型 | 必需 | 描述 |
|------|------|------|------|
| user_id | integer | 是 | 用户ID |
| products | array | 是 | 商品列表 |
| products[].product_id | integer | 是 | 商品ID |
| products[].quantity | integer | 是 | 购买数量 |
| products[].price | number | 是 | 商品单价 |
| shipping_address | object | 是 | 收货地址 |
| shipping_address.recipient | string | 是 | 收件人姓名 |
| shipping_address.phone | string | 是 | 联系电话 |
| shipping_address.address | string | 是 | 详细地址 |
| payment_method | string | 是 | 支付方式（alipay/wechat/credit_card） |

#### Response

**Status Code:** 201 Created

```json
{
  "order_id": 20231114001,
  "user_id": 12345,
  "total_amount": 15997.00,
  "status": "pending_payment",
  "created_at": "2023-11-14T10:30:00Z",
  "payment_url": "http://payment.example.com/pay/20231114001"
}
```

#### Error Response

**Status Code:** 400 Bad Request

```json
{
  "error": "商品库存不足"
}
```

---

### 2. 获取订单详情

**GET** `/api/orders/{order_id}`

根据订单ID获取订单详细信息

#### Path Parameters

| 参数 | 类型 | 必需 | 描述 |
|------|------|------|------|
| order_id | integer | 是 | 订单ID |

#### Example Request

```
GET /api/orders/20231114001
```

#### Response

**Status Code:** 200 OK

```json
{
  "order_id": 20231114001,
  "user_id": 12345,
  "status": "paid",
  "total_amount": 15997.00,
  "products": [
    {
      "product_id": 1001,
      "product_name": "iPhone 15 Pro",
      "quantity": 2,
      "price": 5999.00,
      "subtotal": 11998.00
    },
    {
      "product_id": 1002,
      "product_name": "AirPods Pro",
      "quantity": 1,
      "price": 3999.00,
      "subtotal": 3999.00
    }
  ],
  "shipping_address": {
    "recipient": "张三",
    "phone": "13800138000",
    "address": "北京市朝阳区xxx街道xxx号"
  },
  "payment_method": "alipay",
  "payment_time": "2023-11-14T10:35:00Z",
  "created_at": "2023-11-14T10:30:00Z",
  "updated_at": "2023-11-14T10:35:00Z"
}
```

#### Error Response

**Status Code:** 404 Not Found

```json
{
  "error": "订单不存在"
}
```

---

### 3. 更新订单状态

**PUT** `/api/orders/{order_id}/status`

更新订单的状态

#### Path Parameters

| 参数 | 类型 | 必需 | 描述 |
|------|------|------|------|
| order_id | integer | 是 | 订单ID |

#### Request Body

```json
{
  "status": "shipped",
  "tracking_number": "SF1234567890"
}
```

#### Parameters

| 参数 | 类型 | 必需 | 描述 |
|------|------|------|------|
| status | string | 是 | 订单状态（pending_payment/paid/shipped/delivered/cancelled） |
| tracking_number | string | 否 | 物流单号（状态为shipped时必需） |

#### Response

**Status Code:** 200 OK

```json
{
  "order_id": 20231114001,
  "status": "shipped",
  "tracking_number": "SF1234567890",
  "updated_at": "2023-11-14T14:00:00Z",
  "message": "订单状态更新成功"
}
```

#### Error Response

**Status Code:** 400 Bad Request

```json
{
  "error": "无效的订单状态"
}
```

---

## Order Status Flow

订单状态流转：

```
pending_payment (待支付)
    ↓
paid (已支付)
    ↓
shipped (已发货)
    ↓
delivered (已送达)

或者任何状态 → cancelled (已取消)
```

## Error Codes

| 错误码 | 描述 |
|--------|------|
| 400 | 请求参数错误 |
| 401 | 未授权 |
| 404 | 订单不存在 |
| 409 | 订单状态冲突 |
| 500 | 服务器内部错误 |

## Notes

- 所有时间戳使用ISO 8601格式（UTC时区）
- 金额单位为人民币（CNY），保留两位小数
- API需要在请求头中包含认证令牌：`Authorization: Bearer {token}`
- 订单创建后30分钟内未支付将自动取消
