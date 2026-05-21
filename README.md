# BinoutProcessor

**A high-performance interface for programmatic extraction of LS-DYNA binary output (binout) data.**

---

## 🛠 Technical Overview

`BinoutProcessor` abstracts the complexity of the LS-DYNA binary format, providing a robust mapping layer between human-readable legend entries and the underlying numeric data arrays.

### Key Features
- **Automated Legend Mapping:** Resolves 80-character fixed-width legend strings to numeric indices.
- **Component Extraction:** Single-method access to Time, Displacement, Force, and Velocity curves.
- **Robust Error Handling:** Custom exception classes for missing data or malformed requests.
- **Optimized Data Flow:** Built on `lasso-python` and `numpy` for high-speed processing of large simulation files.

---

## 📊 System Architecture

```mermaid
graph LR
    subgraph User_Interface
        A[extract_data] --> B[get_legend_info]
    end
    
    subgraph Logic_Layer
        B --> C{ID Resolution}
        C -->|Legend| D[Parse 80-char Width]
        C -->|Numeric| E[Direct Index Lookup]
    end
    
    subgraph Data_Layer
        D --> F[LS-DYNA Binout Files]
        E --> F
        F --> G[Numpy Array Output]
    end

    style G fill:#f9f,stroke:#333,stroke-width:2px
```

---

## 🚀 Quick Start

### Installation
```bash
pip install lasso-python numpy
```

### Implementation
```python
from binout_processor import BinoutProcessor

# Initialize and load multi-part binout files
proc = BinoutProcessor("binout*")

# Extract time vector
time = proc.extract_data("deforc", "time")

# Extract specific component via Legend Name
data = proc.extract_data(
    database="deforc",
    request_type="legend",
    request="FX FRONT LEFT",
    component="force"
)
```

---

## 🔍 API Key Points

| Feature | Description | Requirement |
| :--- | :--- | :--- |
| **Time Access** | Direct retrieval of simulation time steps | `request_type='time'` |
| **Legend Mapping** | Maps descriptive strings to binary indices | `request_type='legend'` |
| **ID Access** | Access data via known Global IDs | `request_type='ids'` |
| **Auto-Detection** | Handles specialized IDs (e.g., `sbtout`) | Automatic |

---

## ⚖️ License
This project is licensed under the MIT License.

**Professional-grade simulation data extraction, simplified.**