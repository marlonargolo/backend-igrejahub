package com.igrejahub.reports.mapper;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.igrejahub.reports.dto.ReportJobDto;
import com.igrejahub.reports.entity.ReportJob;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Component;

@Component
@RequiredArgsConstructor
public class ReportJobMapper {
    private final ObjectMapper objectMapper;

    public ReportJobDto toDto(ReportJob entity) {
        if (entity == null) return null;
        ReportJobDto dto = new ReportJobDto();
        dto.setId(entity.getId());
        dto.setName(entity.getName());
        dto.setType(entity.getType());
        dto.setFormat(entity.getFormat());
        dto.setStatus(entity.getStatus());
        dto.setFilters(fromJson(entity.getFilters()));
        dto.setFileUrl(entity.getFileUrl());
        dto.setErrorMessage(entity.getErrorMessage());
        dto.setCreatedAt(entity.getCreatedAt());
        dto.setCompletedAt(entity.getCompletedAt());
        dto.setExpiresAt(entity.getExpiresAt());
        return dto;
    }

    private Object fromJson(Object stored) {
        if (!(stored instanceof String text)) return stored;
        try {
            return objectMapper.readValue(text, Object.class);
        } catch (Exception e) {
            return text;
        }
    }
}
