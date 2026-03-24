import logging
from abc import ABC, abstractmethod
from pipeline.models import MetricRecord

logger = logging.getLogger(__name__)


class BaseAdapter(ABC):
    name: str = ""

    @abstractmethod
    def collect(self) -> list[dict]:
        ...

    @abstractmethod
    def transform_row(self, row: dict) -> list[MetricRecord]:
        ...

    def run(self) -> list[MetricRecord]:
        try:
            raw_rows = self.collect()
            logger.info(f"[{self.name}] Collected {len(raw_rows)} rows")
        except Exception as e:
            logger.error(f"[{self.name}] Collection failed: {e}")
            return []
        records = []
        for row in raw_rows:
            try:
                records.extend(self.transform_row(row))
            except Exception as e:
                logger.warning(f"[{self.name}] Transform failed for row: {e}")
        logger.info(f"[{self.name}] Produced {len(records)} metric records")
        return records
