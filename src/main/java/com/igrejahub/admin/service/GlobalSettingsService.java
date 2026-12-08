package com.igrejahub.admin.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.igrejahub.admin.entity.OrganizationSetting;
import com.igrejahub.admin.repository.OrganizationSettingRepository;
import com.igrejahub.audit.service.AuditLogService;
import com.igrejahub.common.tenant.TenantContext;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.HashMap;
import java.util.Map;

/**
 * Configurações globais da organização (administração externa — ROOT).
 * Modelo chave/valor: segurança, política de senha, email, integrações etc.
 */
@Slf4j
@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class GlobalSettingsService {

    private final OrganizationSettingRepository settingRepository;
    private final AuditLogService auditLogService;
    private final ObjectMapper objectMapper;

    public Map<String, Object> getSettings() {
        Long orgId = TenantContext.getCurrentTenant();
        Map<String, Object> settings = new HashMap<>();
        for (OrganizationSetting s : settingRepository.findByOrganizationId(orgId)) {
            settings.put(s.getSettingKey(), fromJson(s.getSettingValue()));
        }
        return settings;
    }

    @Transactional
    public Object updateSetting(String key, Object value) {
        Long orgId = TenantContext.getCurrentTenant();
        OrganizationSetting setting = settingRepository.findByOrganizationIdAndSettingKey(orgId, key)
            .orElseGet(() -> OrganizationSetting.builder()
                .organizationId(orgId)
                .settingKey(key)
                .build());
        Object oldValue = fromJson(setting.getSettingValue());
        setting.setSettingValue(toJson(value));
        setting.setUpdatedAt(LocalDateTime.now());
        settingRepository.save(setting);
        auditLogService.logAction("UPDATE_GLOBAL_SETTING", "ORGANIZATION_SETTING", setting.getId(),
            Map.of("key", key, "value", oldValue != null ? oldValue : ""),
            Map.of("key", key, "value", value != null ? value : ""));
        return value;
    }

    /**
     * settingValue é mapeado como Object (@JdbcTypeCode(SqlTypes.JSON)) para
     * aceitar qualquer formato. O JacksonJsonFormatMapper do Hibernate, porém,
     * trata um atributo java.lang.Object como "já é uma String JSON" — faz um
     * cast direto em vez de serializar via Jackson — e quebra com
     * ClassCastException sempre que o valor não é String (ex.: um Map vindo
     * de uma configuração estruturada). Por isso serializamos/desserializamos
     * explicitamente aqui.
     */
    private Object toJson(Object value) {
        if (value == null || value instanceof String) return value;
        try {
            return objectMapper.writeValueAsString(value);
        } catch (Exception e) {
            log.warn("Falha ao serializar valor de configuração para JSON: {}", e.getMessage());
            return String.valueOf(value);
        }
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
