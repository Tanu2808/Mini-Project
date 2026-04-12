package com.careerguide.entity;

import jakarta.persistence.*;
import lombok.*;
import org.hibernate.annotations.CreationTimestamp;

import java.time.LocalDateTime;

/**
 * Records every user interaction with a job posting or course.
 * Used by the collaborative-filtering layer to improve recommendation quality.
 * Interaction types: VIEW, APPLY, COMPLETE_COURSE.
 * A COMPLETE_COURSE event triggers an async SGI recomputation in SgiService.
 */
@Entity
@Table(name = "user_interactions", indexes = {
    @Index(name = "idx_ui_user_id", columnList = "user_id"),
    @Index(name = "idx_ui_job_id",  columnList = "job_id"),
})
@Data
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class UserInteraction {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    /**
     * References User.id which is a VARCHAR(36) UUID string.
     * Not a FK constraint so the table can be populated independently.
     */
    @Column(name = "user_id", nullable = false, columnDefinition = "VARCHAR(36)")
    private String userId;

    /**
     * References Job.id which is a VARCHAR(36) UUID string.
     */
    @Column(name = "job_id", nullable = false, columnDefinition = "VARCHAR(36)")
    private String jobId;

    @Enumerated(EnumType.STRING)
    @Column(name = "interaction_type", nullable = false, length = 20)
    private InteractionType interactionType;

    @CreationTimestamp
    @Column(name = "timestamp", updatable = false)
    private LocalDateTime timestamp;

    /** Optional: how long the user spent on the job/course page (seconds). */
    @Column(name = "duration_seconds")
    private Integer durationSeconds;

    public enum InteractionType {
        VIEW,
        APPLY,
        COMPLETE_COURSE
    }
}
