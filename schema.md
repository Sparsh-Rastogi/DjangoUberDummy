# Database Schema & Entity Specifications

## 1. Ride Request (`RideRequest`)
Stores requests initiated by riders to find an available driver.

| Field Name | Type | Constraints / Defaults | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer / UUID | Primary Key, Auto-increment | Unique identifier for the ride request |
| `riderID` | Integer / UUID | Required | Identifier of the rider placing the request |
| `x_coordinate` | Float / Decimal | Required | X-coordinate of pickup location |
| `y_coordinate` | Float / Decimal | Required | Y-coordinate of pickup location |
| `ride_amount` | Decimal(10, 2) | Required | Fare amount for the ride |
| `assigned_driver_id` | Integer / UUID | Nullable, ForeignKey(`Driver`) | Driver assigned to this request (null if pending) |
| `status` | String | Choices: `PENDING`, `ACCEPTED`, `REJECTED`, `COMPLETED`, `CANCELLED`. Default: `PENDING` | Current state of the ride request |
| `created_at` | DateTime | Auto-now-add | Timestamp when request was created |

---

## 2. Drivers (`Driver`)
Stores driver profile, location, availability, and financial tracking.

| Field Name | Type | Constraints / Defaults | Description |
| :--- | :--- | :--- | :--- |
| `id` (Driver ID) | Integer / UUID | Primary Key, Auto-increment | Unique identifier for the driver |
| `name` | String(100) | Required | Full name of the driver |
| `x_coordinate` | Float / Decimal | Required | Current X-coordinate of driver |
| `y_coordinate` | Float / Decimal | Required | Current Y-coordinate of driver |
| `is_available` | Boolean | Default: `True` | Whether driver is currently free to accept rides |
| `total_earning` | Decimal(10, 2) | Default: `0.00` | Cumulative earnings initialized at 0 |
| `updated_at` | DateTime | Auto-now | Timestamp of last location or status update |

---

## Architectural Review & Schema Suggestions

1. **Coordinate System & Distance Formula**:
   - Using Cartesian `(x, y)` coordinates allows for simple Euclidean distance:
     $$\text{Distance} = \sqrt{(x_{\text{driver}} - x_{\text{pickup}})^2 + (y_{\text{driver}} - y_{\text{pickup}})^2}$$
   - This simplifies spatial queries and matching logic.

2. **Earnings Update Logic**:
   - Upon driver assignment and ride acceptance, `driver.total_earning` should automatically increase by `ride_amount`:
     $$\text{TotalEarning}_{\text{new}} = \text{TotalEarning}_{\text{old}} + \text{RideAmount}$$
   - `driver.is_available` is toggled to `False` when assigned to a ride, and reset to `True` upon ride completion.

3. **Recommended Field Additions to `RideRequest`**:
   - `status`: Crucial for tracking lifecycle (`PENDING` vs `ACCEPTED` vs `COMPLETED`).
   - `assigned_driver_id`: Essential for mapping which driver accepted the request.
