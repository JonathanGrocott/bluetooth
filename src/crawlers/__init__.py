"""
Web crawlers for Bluetooth SIG specifications
"""

from .spec_extractor import SpecificationExtractor
from .html_downloader import HTMLSpecDownloader

__all__ = ['SpecificationExtractor', 'HTMLSpecDownloader']
