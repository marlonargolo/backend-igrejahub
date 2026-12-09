package com.igrejahub.roles.mapper;

import com.igrejahub.permissions.entity.Permission;
import com.igrejahub.roles.dto.RoleDto;
import com.igrejahub.roles.entity.Role;
import org.springframework.stereotype.Component;

import java.util.stream.Collectors;

@Component
public class RoleMapper {
    public RoleDto toDto(Role entity) {
        if (entity == null) return null;
        RoleDto dto = new RoleDto();
        dto.setId(entity.getId());
        dto.setName(entity.getName());
        dto.setDescription(entity.getDescription());
        dto.setActive(entity.isActive());
        dto.setSystem(entity.isSystem());
        dto.setPermissionIds(entity.getPermissions().stream()
            .map(Permission::getId).collect(Collectors.toSet()));
        dto.setPermissionNames(entity.getPermissions().stream()
            .map(Permission::getName).collect(Collectors.toSet()));
        return dto;
    }
}
