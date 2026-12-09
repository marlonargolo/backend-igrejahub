package com.igrejahub.accounting.dto;

import lombok.Data;

@Data
public class ChartOfAccountDto {
    private Long id;
    private String code;
    private String name;
    private String accountType;
    private Long parentId;
    private Integer level;
    private String normalBalance;
    private Boolean analytical;
    private Boolean active;
}
