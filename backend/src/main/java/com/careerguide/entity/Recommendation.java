package com.careerguide.entity;

import io.hypersistence.utils.hibernate.type.json.JsonType;
import jakarta.persistence.*;
import lombok.*;
import org.hibernate.annotations.CreationTimestamp;
import org.hibernate.annotations.Type;

import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.List;

@Entity
@Table(name = "recommendations")
@Data
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class Recommendation {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "user_id", nullable = false)
    @ToString.Exclude
    @EqualsAndHashCode.Exclude
    private User user;

    @ManyToOne(fetch = FetchType.EAGER)
    @JoinColumn(name = "job_id", nullable = false)
    private Job job;

    @Column(name = "sgi_score", precision = 4, scale = 3)
    private BigDecimal sgiScore;

    /** Cosine SGI alias — kept for backward compatibility. */
    @Column(name = "final_score", precision = 4, scale = 3)
    private BigDecimal finalScore;

    /** Raw collaborative-filtering score from the AI service. */
    @Column(name = "cf_score", precision = 4, scale = 3)
    private BigDecimal cfScore;

    /** Hybrid = 0.6 * sgiScore + 0.4 * cfScore (primary ranking score). */
    @Column(name = "hybrid_score", precision = 4, scale = 3)
    private BigDecimal hybridScore;

    /** Number of similar users found during CF computation. */
    @Column(name = "similar_user_count")
    private Integer similarUserCount;

    @Type(JsonType.class)
    @Column(name = "matched_skills", columnDefinition = "json")
    private List<String> matchedSkills;

    @Type(JsonType.class)
    @Column(name = "missing_skills", columnDefinition = "json")
    private List<MissingSkill> missingSkills;

    @Column(name = "confidence_score", precision = 4, scale = 3)
    private BigDecimal confidenceScore;

    @Column(columnDefinition = "TEXT")
    private String explanation;

    @CreationTimestamp
    @Column(name = "created_at", updatable = false)
    private LocalDateTime createdAt;

    @Data
    @NoArgsConstructor
    @AllArgsConstructor
    public static class MissingSkill {
        private String name;
        private double importance;
    }
}
