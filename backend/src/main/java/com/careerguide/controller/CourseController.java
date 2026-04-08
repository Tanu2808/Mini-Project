package com.careerguide.controller;

import com.careerguide.dto.ApiDtos.CourseRecommendationResponse;
import com.careerguide.entity.Course;
import com.careerguide.service.CourseService;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api/courses")
@RequiredArgsConstructor
public class CourseController {

    private final CourseService courseService;

    @GetMapping
    public ResponseEntity<List<Course>> getAllCourses(
            @RequestParam(required = false) String domain) {
        return ResponseEntity.ok(courseService.getAllCourses(domain));
    }

    @GetMapping("/recommendations")
    public ResponseEntity<List<CourseRecommendationResponse>> getCourseRecommendations() {
        return ResponseEntity.ok(courseService.getCourseRecommendations());
    }
}
