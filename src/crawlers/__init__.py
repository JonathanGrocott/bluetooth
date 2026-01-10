"""
Web crawlers for Bluetooth SIG specifications
"""

from .spec_downloader import SpecificationDownloader
from .spec_extractor import SpecificationExtractor

__all__ = ['SpecificationDownloader', 'SpecificationExtractor']
