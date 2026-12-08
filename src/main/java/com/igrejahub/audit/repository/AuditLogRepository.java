package com.igrejahub.audit.repository;

import com.igrejahub.audit.entity.AuditLog;
import com.igrejahub.common.repository.BaseRepository;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;
import java.time.LocalDateTime;

@Repository
public interface AuditLogRepository extends BaseRepository<AuditLog, Long> {
    Page<AuditLog> findByOrganizationIdAndCreatedAtBetween(Long orgId, LocalDateTime start, LocalDateTime end, Pageable pageable);
    Page<AuditLog> findByOrganizationIdAndUserId(Long orgId, Long userId, Pageable pageable);
    Page<AuditLog> findByOrganizationIdAndAction(Long orgId, String action, Pageable pageable);
    Page<AuditLog> findByOrganizationId(Long orgId, Pageable pageable);
    Page<AuditLog> findByOrganizationIdAndEntityTypeAndEntityIdOrderByCreatedAtDesc(
        Long orgId, String entityType, Long entityId, Pageable pageable);

    /**
     * Filtro combinado usado pela administração externa (ROOT): período, Igreja,
     * usuário e tipo de ação, todos opcionais. Query nativa (não JPQL): um
     * parâmetro nulo sem contexto de tipo (ex.: ":startDate IS NULL" sozinho)
     * faz o Postgres falhar com "could not determine data type of parameter"
     * — mesma família do bug já corrigido em MemberRepository. O cast
     * explícito (::bigint/::text/::timestamp) só no lado do IS NULL, como já
     * usado em AdminController, resolve o tipo sem quebrar a comparação.
     */
    @Query(value = "SELECT * FROM audit_logs a WHERE a.organization_id = :orgId " +
           "AND (CAST(:churchId AS bigint) IS NULL OR a.church_id = :churchId) " +
           "AND (CAST(:userId AS bigint) IS NULL OR a.user_id = :userId) " +
           "AND (CAST(:action AS text) IS NULL OR a.action = :action) " +
           "AND (CAST(:startDate AS timestamp) IS NULL OR a.created_at >= :startDate) " +
           "AND (CAST(:endDate AS timestamp) IS NULL OR a.created_at <= :endDate) " +
           "ORDER BY a.created_at DESC",
           countQuery = "SELECT count(*) FROM audit_logs a WHERE a.organization_id = :orgId " +
           "AND (CAST(:churchId AS bigint) IS NULL OR a.church_id = :churchId) " +
           "AND (CAST(:userId AS bigint) IS NULL OR a.user_id = :userId) " +
           "AND (CAST(:action AS text) IS NULL OR a.action = :action) " +
           "AND (CAST(:startDate AS timestamp) IS NULL OR a.created_at >= :startDate) " +
           "AND (CAST(:endDate AS timestamp) IS NULL OR a.created_at <= :endDate)",
           nativeQuery = true)
    Page<AuditLog> findByFilters(
        @Param("orgId") Long orgId,
        @Param("churchId") Long churchId,
        @Param("userId") Long userId,
        @Param("action") String action,
        @Param("startDate") LocalDateTime startDate,
        @Param("endDate") LocalDateTime endDate,
        Pageable pageable);
}
