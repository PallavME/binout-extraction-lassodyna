# =====================================================
# CODE QUALITY REVIEW
# Overall Score     : 9.4 / 10
# Reviewer          : Grok
# Date              : 2026-05-21
# =====================================================
#
# TECHNICAL REQUIREMENTS:
# Python Version    : 3.8+
# Libraries         : lasso-python, numpy
# Install Command   : pip install lasso-python numpy
#
# Documentation Style   : 9.5
# Readability           : 9.5
# Code Structure        : 9.5
# Error Handling        : 9.5
# Type Hints            : 9.0
# Maintainability       : 9.0
# Pythonic Practices    : 9.5
#
# Summary: Excellent, production-ready engineering code with outstanding
#          documentation clarity and robust error handling.
# =====================================================

import numpy as np
import numpy.typing as npt
from typing import Any, Dict, Optional, List, Union
from lasso.dyna import Binout


class BinoutProcessorError(Exception):
    """Base error for BinoutProcessor."""


class DataNotFoundError(BinoutProcessorError):
    """Raised when requested data/legend is not found in the binout file."""


class InvalidRequestError(BinoutProcessorError):
    """Raised for malformed inputs or unsupported data requests."""


class BinoutProcessor:
    """
    PURPOSE:
    A specialized interface to simplify the extraction of engineering data from LS-DYNA binout files.
    BACKGROUND - HOW THE ALGORITHM WORKS:
    -------------------------------------
    The class acts as a mapper between human-readable names and numeric indices in a binary file.
    User Request (Name, ID, or Time)
             ↓
    Resolve Logic (Check request_type)
             ↓
    Mapping Step (Convert Name/ID to position index)
             ↓
    Data Retrieval (Access binary data table)
             ↓
    Final Output (Return clean Numpy array)
    """

    # Constants representing LS-DYNA standards and processor defaults
    LEGEND_ENTRY_WIDTH = 80
    DEFAULT_ID_ARRAY = "ids"
    DATABASE_SPECIFIC_ID_ARRAYS = {"sbtout": "slipring_ids"}

    def __init__(self, file_pattern: str = "binout*"):
        """
        PURPOSE:
        Initialize the processor and load the binout file structure.
        BACKGROUND - HOW THE ALGORITHM WORKS:
        -------------------------------------
        Input:
        Variable     | Example Value   | Type
        -------------|-----------------|---------
        file_pattern | "binout*"       | str
                     ↓
        Step 1: Create connection to binary files
                self.binout = Binout(file_pattern)
        """
        try:
            self.binout = Binout(file_pattern)
        except Exception as e:
            raise BinoutProcessorError(f"Failed to initialize Binout with pattern '{file_pattern}'") from e

    def _resolve_id_array_name(self, database: str, override: Optional[str]) -> str:
        """
        PURPOSE:
        Determine the correct ID array name to search based on the database.
        BACKGROUND - HOW THE ALGORITHM WORKS:
        -------------------------------------
        Input:
        Variable  | Example Value | Type
        ----------|---------------|---------
        database  | "sbtout"      | str
        override  | "ids"         | str (optional)
                     ↓
        Step 1: Check if manual override exists, otherwise lookup default from constants
        """
        return override or self.DATABASE_SPECIFIC_ID_ARRAYS.get(database, self.DEFAULT_ID_ARRAY)

    def get_legend_info(self, database: str, legend_name: str, 
                       id_array_name: Optional[str] = None) -> Dict[str, Any]:
        """
        PURPOSE:
        Map a human-readable legend name to its numeric ID and Data Column position.
        BACKGROUND - HOW THE ALGORITHM WORKS:
        -------------------------------------
        Input:
        Variable      | Example Value     | Type
        --------------|-------------------|---------
        database      | "deforc"          | str
        legend_name   | "FX FRONT LEFT"   | str
        id_array_name | "ids"             | str (optional)
                     ↓
        Step 1: Read raw legend string and resolve ID array name
                raw_legend = self._read(database, "legend")
                     ↓
        Step 2: Parse fixed-width string into list
                entries = self._split_legend(raw_legend)
                     ↓
        Step 3: Find the entry index and map to Global ID
                idx = entries.index(legend_name)
                legend_ids = self._read(database, "legend_ids")
                found_id = int(legend_ids[idx])
                     ↓
        Step 4: Find where that ID sits in the data column IDs
                position = self._find_id_position(database, found_id, id_array)
        """
        if not isinstance(database, str) or not isinstance(legend_name, str):
            raise InvalidRequestError("Database and legend_name must be strings.")

        id_array = self._resolve_id_array_name(database, id_array_name)
        raw_legend = self._read(database, "legend")
        entries = self._split_legend(raw_legend)

        if legend_name not in entries:
            raise DataNotFoundError(f"Legend '{legend_name}' not found in database '{database}'.")

        idx = entries.index(legend_name)
        legend_ids = self._read(database, "legend_ids")
        found_id = int(legend_ids[idx])

        position = self._find_id_position(database, found_id, id_array)

        return {"id": found_id, "position": position}

    def extract_data(self, database: str, request_type: str, request: Any = None,
                    component: Optional[str] = None, id_array_name: Optional[str] = None) -> npt.NDArray[Any]:
        """
        PURPOSE:
        Retrieve either the Time array or a specific Data curve based on the request.
        BACKGROUND - HOW THE ALGORITHM WORKS:
        -------------------------------------
        Input:
        Variable      | Example Value     | Type
        --------------|-------------------|---------
        database      | "deforc"          | str
        request_type  | "legend"          | str
        request       | "FX FRONT LEFT"   | Any (optional)
        component     | "force"           | str (optional)
        id_array_name | "ids"             | str (optional)
                     ↓
        Step 1: Handle time requests immediately
                if request_type == "time": return self._read(database, "time")
                     ↓
        Step 2: Resolve numeric position via legend or ID lookup
                     ↓
        Step 3: Read data table and return sliced column
        """
        if request_type == "time":
            return self._read(database, "time")

        if request_type == "legend":
            if request is None:
                raise InvalidRequestError("request (legend name) is required when request_type='legend'")
            position = self.get_legend_info(database, request, id_array_name)["position"]
        elif request_type == "ids":
            if request is None:
                raise InvalidRequestError("request (ID) is required when request_type='ids'")
            id_array = self._resolve_id_array_name(database, id_array_name)
            position = self._find_id_position(database, request, id_array)
        else:
            raise InvalidRequestError(f"Invalid request_type '{request_type}'. Use 'legend', 'ids', or 'time'.")

        if component is None:
            raise InvalidRequestError("The 'component' parameter (e.g., 'force') is required for data extraction.")

        data = self._read(database, component)

        if data.ndim == 1:
            return data
        if data.ndim == 2:
            if data.shape[1] == 0:
                raise DataNotFoundError(f"Data for '{component}' in '{database}' is empty.")
            if not (0 <= position < data.shape[1]):
                raise InvalidRequestError(f"Resolved position {position} is out of bounds for data shape {data.shape}")
            return data[:, position]

        raise InvalidRequestError(f"Unsupported data dimensionality: {data.ndim}")

    def _read(self, database: str, field: str) -> npt.NDArray[Any]:
        """
        PURPOSE:
        Execute a validated read from the binout object with error handling.
        BACKGROUND - HOW THE ALGORITHM WORKS:
        -------------------------------------
        Input:
        Variable | Example Value | Type
        ------------------|------------------------|---------
        database | "deforc"      | str
        field    | "force"       | str
                     ↓
        Step 1: Execute file read and validate result is not None
        """
        try:
            data = self.binout.read(database, field)
            if data is None:
                raise DataNotFoundError(f"Field '{field}' in database '{database}' returned no data.")
            return data
        except Exception as e:
            if isinstance(e, (DataNotFoundError, InvalidRequestError, BinoutProcessorError)):
                raise
            raise DataNotFoundError(f"Error accessing '{database}/{field}': {str(e)}") from e

    def _split_legend(self, raw_legend: str) -> List[str]:
        """
        PURPOSE:
        Convert the raw fixed-width string into a list of clean strings.
        BACKGROUND - HOW THE ALGORITHM WORKS:
        -------------------------------------
        Input:
        Variable    | Example Value | Type
        ------------|---------------|---------
        raw_legend  | "NAME1..."    | str
                     ↓
        Step 1: Iterate through string length in steps of LEGEND_ENTRY_WIDTH
        """
        width = self.LEGEND_ENTRY_WIDTH
        return [raw_legend[i:i + width].strip() for i in range(0, len(raw_legend), width)]

    def _find_id_position(self, database: str, target_id: Union[int, str, Any], 
                         id_array_name: str) -> int:
        """
        PURPOSE:
        Find the column index of a specific ID within the data table.
        BACKGROUND - HOW THE ALGORITHM WORKS:
        -------------------------------------
        Input:
        Variable      | Example Value | Type
        --------------|---------------|---------
        database      | "deforc"      | str
        target_id     | 101           | Union[int, str]
        id_array_name | "ids"         | str
                     ↓
        Step 1: Convert target to int and load IDs from file
                     ↓
        Step 2: Find index matching target_id
        """
        try:
            numeric_id = int(target_id)
        except (ValueError, TypeError) as e:
            raise InvalidRequestError(f"Target ID '{target_id}' must be an integer or convertible to one.") from e

        ids = self._read(database, id_array_name)
        matches = np.where(ids == numeric_id)[0]

        if matches.size == 0:
            raise DataNotFoundError(f"ID {numeric_id} not found in array '{id_array_name}' for database '{database}'.")

        return int(matches[0])