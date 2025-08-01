"""
Data Classifier for automatic data type classification.
Provides pattern matching and metadata extraction for Vietnamese text data.
"""

import re
from typing import Dict, List, Any, Optional, Tuple
from data_models import DataType, DataEntry
from datetime import datetime


class DataClassifier:
    """
    Classifier for automatically identifying data types and extracting metadata
    from Vietnamese text data using pattern matching.
    """
    
    def __init__(self):
        """Initialize the classifier with Vietnamese-specific patterns."""
        self._init_patterns()
    
    def _init_patterns(self) -> None:
        """Initialize regex patterns for Vietnamese data classification."""
        
        # Personal information patterns
        self.personal_patterns = {
            'name': [
                r'(?:tên|họ tên|tôi là|mình là|em là)\s*:?\s*([A-ZÀÁẠẢÃÂẦẤẬẨẪĂẰẮẶẲẴÈÉẸẺẼÊỀẾỆỂỄÌÍỊỈĨÒÓỌỎÕÔỒỐỘỔỖƠỜỚỢỞỠÙÚỤỦŨƯỪỨỰỬỮỲÝỴỶỸĐ][a-zàáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]*(?:\s+[A-ZÀÁẠẢÃÂẦẤẬẨẪĂẰẮẶẲẴÈÉẸẺẼÊỀẾỆỂỄÌÍỊỈĨÒÓỌỎÕÔỒỐỘỔỖƠỜỚỢỞỠÙÚỤỦŨƯỪỨỰỬỮỲÝỴỶỸĐ][a-zàáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]*)*)',
                r'([A-ZÀÁẠẢÃÂẦẤẬẨẪĂẰẮẶẲẴÈÉẸẺẼÊỀẾỆỂỄÌÍỊỈĨÒÓỌỎÕÔỒỐỘỔỖƠỜỚỢỞỠÙÚỤỦŨƯỪỨỰỬỮỲÝỴỶỸĐ][a-zàáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]*(?:\s+[A-ZÀÁẠẢÃÂẦẤẬẨẪĂẰẮẶẲẴÈÉẸẺẼÊỀẾỆỂỄÌÍỊỈĨÒÓỌỎÕÔỒỐỘỔỖƠỜỚỢỞỠÙÚỤỦŨƯỪỨỰỬỮỲÝỴỶỸĐ][a-zàáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]*){1,3})'
            ],
            'age': [
                r'(?:tuổi|năm sinh)\s*:?\s*(\d{1,3})',
                r'(\d{1,3})\s*tuổi',
                r'sinh năm\s*(\d{4})'
            ],
            'address': [
                r'(?:địa chỉ|ở|sống tại|quê)\s*:?\s*([^,\n]+(?:,\s*[^,\n]+)*)',
                r'(?:phường|quận|huyện|tỉnh|thành phố)\s+([^,\n]+)'
            ],
            'id_number': [
                r'(?:CMND|căn cước|cccd|số cmnd)\s*:?\s*(\d{9,12})',
                r'(\d{9}|\d{12})'  # 9 or 12 digit ID numbers
            ],
            'occupation': [
                r'(?:nghề nghiệp|công việc|làm)\s*:?\s*([^,\n]+)',
                r'(?:là|làm)\s+(giáo viên|bác sĩ|kỹ sư|sinh viên|học sinh|[^,\n]+)'
            ]
        }
        
        # Contact information patterns
        self.contact_patterns = {
            'phone': [
                r'(?:số điện thoại|điện thoại|sdt|phone|di động)\s*:?\s*([+]?[\d\s\-\(\)]{8,15})',
                r'([+]?84[\d\s\-]{8,11})',  # Vietnamese phone format
                r'(0[\d\s\-]{8,10})',  # Local phone format
                r'(\d{3,4}[\-\s]?\d{3,4}[\-\s]?\d{3,4})'  # General phone pattern
            ],
            'email': [
                r'(?:email|mail|thư điện tử)\s*:?\s*([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})',
                r'([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})'
            ],
            'social_media': [
                r'(?:facebook|fb)\s*:?\s*([^\s,\n]+)',
                r'(?:zalo|telegram|viber)\s*:?\s*([^\s,\n]+)',
                r'(?:instagram|ig)\s*:?\s*([^\s,\n]+)'
            ]
        }
        
        # Document patterns
        self.document_patterns = {
            'title': [
                r'^([A-ZÀÁẠẢÃÂẦẤẬẨẪĂẰẮẶẲẴÈÉẸẺẼÊỀẾỆỂỄÌÍỊỈĨÒÓỌỎÕÔỒỐỘỔỖƠỜỚỢỞỠÙÚỤỦŨƯỪỨỰỬỮỲÝỴỶỸĐ][^\n]{5,100})',
                r'(?:tiêu đề|chủ đề|tên tài liệu)\s*:?\s*([^\n]+)'
            ],
            'date': [
                r'(\d{1,2}[\/\-]\d{1,2}[\/\-]\d{2,4})',
                r'(?:ngày|date)\s*:?\s*(\d{1,2}[\/\-]\d{1,2}[\/\-]\d{2,4})'
            ],
            'keywords': [
                r'(?:từ khóa|keywords|tags)\s*:?\s*([^\n]+)',
                r'#(\w+)'  # Hashtags
            ]
        }
        
        # Sensitive data patterns
        self.sensitive_patterns = [
            r'\d{9,12}',  # ID numbers
            r'[+]?84[\d\s\-]{8,11}',  # Phone numbers
            r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}',  # Email
            r'(?:mật khẩu|password|pass)\s*:?\s*\S+',  # Passwords
            r'(?:tài khoản|account|username)\s*:?\s*\S+'  # Usernames
        ]
    
    def classify_data(self, data: str) -> DataType:
        """
        Classify data type based on content analysis.
        
        Args:
            data: Text data to classify
            
        Returns:
            DataType: Classified data type
        """
        if not data or not data.strip():
            return DataType.OTHER
        
        data_lower = data.lower().strip()
        
        # Count matches for each category
        personal_score = self._count_pattern_matches(data, self.personal_patterns)
        contact_score = self._count_pattern_matches(data, self.contact_patterns)
        document_score = self._count_pattern_matches(data, self.document_patterns)
        
        # Additional heuristics with higher weights
        if self._is_personal_info_context(data_lower):
            personal_score += 1
        
        if self._is_contact_context(data_lower):
            contact_score += 3  # Higher weight for contact context
        
        if self._is_document_context(data_lower):
            document_score += 3  # Higher weight for document context
        
        # Determine classification based on highest score
        max_score = max(personal_score, contact_score, document_score)
        
        if max_score == 0:
            return DataType.NOTE if len(data) < 500 else DataType.OTHER
        
        # Use tie-breaking logic - prefer more specific types
        if contact_score == max_score and contact_score > 0:
            return DataType.CONTACT
        elif document_score == max_score and document_score > 0:
            return DataType.DOCUMENT
        elif personal_score == max_score and personal_score > 0:
            return DataType.PERSONAL_INFO
        else:
            return DataType.NOTE if len(data) < 500 else DataType.OTHER
    
    def _count_pattern_matches(self, data: str, pattern_dict: Dict[str, List[str]]) -> int:
        """Count total pattern matches in data."""
        count = 0
        for patterns in pattern_dict.values():
            for pattern in patterns:
                matches = re.findall(pattern, data, re.IGNORECASE | re.MULTILINE)
                count += len(matches)
        return count
    
    def _is_personal_info_context(self, data: str) -> bool:
        """Check if data contains personal information context keywords."""
        personal_keywords = [
            'thông tin cá nhân', 'hồ sơ', 'giới thiệu bản thân',
            'về tôi', 'profile', 'cv', 'sơ yếu lý lịch'
        ]
        return any(keyword in data for keyword in personal_keywords)
    
    def _is_contact_context(self, data: str) -> bool:
        """Check if data contains contact information context keywords."""
        contact_keywords = [
            'liên hệ', 'thông tin liên lạc', 'contact', 'danh bạ',
            'số điện thoại', 'email', 'địa chỉ liên hệ', 'sdt', 'phone'
        ]
        return any(keyword in data for keyword in contact_keywords)
    
    def _is_document_context(self, data: str) -> bool:
        """Check if data contains document context keywords."""
        document_keywords = [
            'tài liệu', 'báo cáo', 'bài viết', 'document', 'file',
            'ghi chú', 'note', 'memo', 'thông báo'
        ]
        return any(keyword in data for keyword in document_keywords)
    
    def extract_metadata(self, data: str, data_type: DataType) -> Dict[str, Any]:
        """
        Extract structured metadata from data based on its type.
        
        Args:
            data: Text data to analyze
            data_type: Classified data type
            
        Returns:
            Dict[str, Any]: Extracted metadata
        """
        metadata = {
            'extracted_at': datetime.now().isoformat(),
            'data_length': len(data),
            'word_count': len(data.split()),
            'language': 'vi'  # Vietnamese
        }
        
        if data_type == DataType.PERSONAL_INFO:
            metadata.update(self._extract_personal_metadata(data))
        elif data_type == DataType.CONTACT:
            metadata.update(self._extract_contact_metadata(data))
        elif data_type == DataType.DOCUMENT:
            metadata.update(self._extract_document_metadata(data))
        
        # Add sensitivity flag
        metadata['is_sensitive'] = self.is_sensitive_data(data)
        
        return metadata
    
    def _extract_personal_metadata(self, data: str) -> Dict[str, Any]:
        """Extract personal information metadata."""
        metadata = {}
        
        # Extract names - improved pattern matching
        names = []
        for pattern in self.personal_patterns['name']:
            matches = re.findall(pattern, data, re.IGNORECASE)
            names.extend(matches)
        
        # Clean and filter names
        if names:
            cleaned_names = []
            for name in names:
                name = name.strip()
                # Filter out non-name matches
                if len(name) > 2 and not any(char.isdigit() for char in name):
                    cleaned_names.append(name)
            if cleaned_names:
                metadata['names'] = list(set(cleaned_names))
        
        # Extract age information
        ages = []
        for pattern in self.personal_patterns['age']:
            matches = re.findall(pattern, data, re.IGNORECASE)
            ages.extend(matches)
        if ages:
            valid_ages = []
            for age in ages:
                if age.isdigit() and 1 <= int(age) <= 120:
                    valid_ages.append(int(age))
            if valid_ages:
                metadata['ages'] = list(set(valid_ages))
        
        # Extract addresses
        addresses = []
        for pattern in self.personal_patterns['address']:
            matches = re.findall(pattern, data, re.IGNORECASE)
            addresses.extend(matches)
        if addresses:
            cleaned_addresses = [addr.strip() for addr in addresses if len(addr.strip()) > 5]
            if cleaned_addresses:
                metadata['addresses'] = list(set(cleaned_addresses))
        
        # Extract occupations
        occupations = []
        for pattern in self.personal_patterns['occupation']:
            matches = re.findall(pattern, data, re.IGNORECASE)
            occupations.extend(matches)
        if occupations:
            cleaned_occupations = [occ.strip() for occ in occupations if len(occ.strip()) > 2]
            if cleaned_occupations:
                metadata['occupations'] = list(set(cleaned_occupations))
        
        return metadata
    
    def _extract_contact_metadata(self, data: str) -> Dict[str, Any]:
        """Extract contact information metadata."""
        metadata = {}
        
        # Extract phone numbers
        phones = []
        for pattern in self.contact_patterns['phone']:
            matches = re.findall(pattern, data, re.IGNORECASE)
            phones.extend(matches)
        if phones:
            # Clean up phone numbers (remove newlines and extra spaces)
            cleaned_phones = []
            for phone in phones:
                cleaned = re.sub(r'[\s\-\(\)\n\r]+', '', phone.strip())
                if len(cleaned) >= 8:  # Valid phone number length
                    cleaned_phones.append(cleaned)
            if cleaned_phones:
                metadata['phone_numbers'] = list(set(cleaned_phones))
        
        # Extract emails
        emails = []
        for pattern in self.contact_patterns['email']:
            matches = re.findall(pattern, data, re.IGNORECASE)
            emails.extend(matches)
        if emails:
            # Clean up emails
            cleaned_emails = [email.strip().replace('\n', '').replace('\r', '') for email in emails]
            cleaned_emails = [email for email in cleaned_emails if '@' in email and '.' in email]
            if cleaned_emails:
                metadata['emails'] = list(set(cleaned_emails))
        
        # Extract social media
        social_media = []
        for pattern in self.contact_patterns['social_media']:
            matches = re.findall(pattern, data, re.IGNORECASE)
            social_media.extend(matches)
        if social_media:
            # Clean up social media handles
            cleaned_social = [social.strip().replace('\n', '').replace('\r', '') for social in social_media]
            cleaned_social = [social for social in cleaned_social if len(social) > 2]
            if cleaned_social:
                metadata['social_media'] = list(set(cleaned_social))
        
        return metadata
    
    def _extract_document_metadata(self, data: str) -> Dict[str, Any]:
        """Extract document metadata."""
        metadata = {}
        
        # Extract titles - look for lines that start with capital letters
        titles = []
        lines = data.split('\n')
        for line in lines:
            line = line.strip()
            if line and len(line) > 5 and line[0].isupper():
                # Check if it looks like a title (not too long, not starting with common words)
                if len(line) < 100 and not line.lower().startswith(('tôi', 'mình', 'em', 'anh', 'chị')):
                    titles.append(line)
        
        # Also use regex patterns
        for pattern in self.document_patterns['title']:
            matches = re.findall(pattern, data, re.MULTILINE)
            titles.extend(matches)
        
        if titles:
            # Remove duplicates and clean
            cleaned_titles = list(set([title.strip() for title in titles if len(title.strip()) > 3]))
            if cleaned_titles:
                metadata['titles'] = cleaned_titles
        
        # Extract dates
        dates = []
        for pattern in self.document_patterns['date']:
            matches = re.findall(pattern, data, re.IGNORECASE)
            dates.extend(matches)
        if dates:
            metadata['dates'] = list(set(dates))
        
        # Extract keywords/hashtags
        keywords = []
        for pattern in self.document_patterns['keywords']:
            matches = re.findall(pattern, data, re.IGNORECASE)
            keywords.extend(matches)
        if keywords:
            metadata['keywords'] = list(set(keywords))
        
        return metadata
    
    def is_sensitive_data(self, data: str) -> bool:
        """
        Check if data contains sensitive information that should be encrypted.
        
        Args:
            data: Text data to check
            
        Returns:
            bool: True if data contains sensitive information
        """
        # Check for ID numbers (9 or 12 digits)
        if re.search(r'\b\d{9}\b|\b\d{12}\b', data):
            return True
        
        # Check for phone numbers
        if re.search(r'[+]?84[\d\s\-]{8,11}|0[\d\s\-]{8,10}', data):
            return True
        
        # Check for emails
        if re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', data):
            return True
        
        # Check for sensitive keywords
        sensitive_keywords = [
            'mật khẩu', 'password', 'pass', 'pin', 'mã pin',
            'số tài khoản', 'account number', 'thẻ tín dụng',
            'credit card', 'cccd', 'cmnd', 'passport', 'hộ chiếu'
        ]
        
        data_lower = data.lower()
        return any(keyword in data_lower for keyword in sensitive_keywords)
    
    def get_classification_confidence(self, data: str, data_type: DataType) -> float:
        """
        Calculate confidence score for a classification.
        
        Args:
            data: Text data that was classified
            data_type: The assigned data type
            
        Returns:
            float: Confidence score between 0.0 and 1.0
        """
        if not data or not data.strip():
            return 0.0
        
        # Count matches for the assigned type
        if data_type == DataType.PERSONAL_INFO:
            matches = self._count_pattern_matches(data, self.personal_patterns)
            context_bonus = 0.2 if self._is_personal_info_context(data.lower()) else 0
        elif data_type == DataType.CONTACT:
            matches = self._count_pattern_matches(data, self.contact_patterns)
            context_bonus = 0.2 if self._is_contact_context(data.lower()) else 0
        elif data_type == DataType.DOCUMENT:
            matches = self._count_pattern_matches(data, self.document_patterns)
            context_bonus = 0.2 if self._is_document_context(data.lower()) else 0
        else:
            return 0.5  # Default confidence for OTHER/NOTE types
        
        # Calculate base confidence from pattern matches
        base_confidence = min(matches * 0.3, 0.8)
        
        # Add context bonus
        confidence = min(base_confidence + context_bonus, 1.0)
        
        return max(confidence, 0.1)  # Minimum confidence