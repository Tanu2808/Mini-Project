package com.careerguide.entity;

import io.hypersistence.utils.hibernate.type.json.JsonType;
import jakarta.persistence.*;
import lombok.*;
import org.hibernate.annotations.Type;

import java.util.List;
import java.util.UUID;

@Entity
@Table(name = "jobs")
@Data
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class Job {

    @Id
    @Column(columnDefinition = "VARCHAR(36)")
    private String id;

    @Column(nullable = false)
    private String title;

    @Column
    private String domain;

    @Column
    private String company;

    @Column(columnDefinition = "TEXT")
    private String description;

    @Type(JsonType.class)
    @Column(name = "required_skills", columnDefinition = "json")
    private List<SkillRequirement> requiredSkills;

    @PrePersist
    public void generateId() {
        if (id == null) {
            id = UUID.randomUUID().toString();
        }
    }

    @Data
    @NoArgsConstructor
    @AllArgsConstructor
    public static class SkillRequirement {
        private String name;
        private double importance;
    }
}
